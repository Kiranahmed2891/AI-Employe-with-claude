"""
odoo_mcp_server.py
MCP server for Odoo Online (https://giaic3.odoo.com).
Uses built-in xmlrpc.client — no extra dependencies beyond mcp.

Tools:
  create_invoice(customer_name, amount, description)  → creates draft invoice
  list_invoices(limit=10)                             → recent invoices
  get_customer(name)                                  → search customer by name
  create_customer(name, email, phone)                 → create new customer
  get_accounting_summary()                            → monthly totals + overdue

Config: loaded from odoo_config.env in the same directory.
"""

import logging
import os
import xmlrpc.client
from datetime import date, datetime
from pathlib import Path

from mcp.server.fastmcp import FastMCP

# ---------------------------------------------------------------------------
# Load odoo_config.env
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).parent.resolve()
ENV_FILE = BASE_DIR / "odoo_config.env"


def _load_env(path: Path) -> None:
    if not path.exists():
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key   = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


_load_env(ENV_FILE)

ODOO_URL      = os.environ.get("ODOO_URL", "").rstrip("/")
ODOO_DB       = os.environ.get("ODOO_DB", "")
ODOO_USERNAME = os.environ.get("ODOO_USERNAME", "")
ODOO_API_KEY  = os.environ.get("ODOO_API_KEY", "")

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

LOGS_DIR = BASE_DIR / "Logs"
LOGS_DIR.mkdir(exist_ok=True)

log_file = LOGS_DIR / f"odoo_mcp_{datetime.now().strftime('%Y-%m-%d')}.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(log_file, encoding="utf-8")],
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# MCP Server
# ---------------------------------------------------------------------------

mcp = FastMCP("Odoo MCP Server")

# ---------------------------------------------------------------------------
# Odoo XML-RPC helpers
# ---------------------------------------------------------------------------


def _check_config() -> None:
    missing = [
        k for k, v in {
            "ODOO_URL":      ODOO_URL,
            "ODOO_DB":       ODOO_DB,
            "ODOO_USERNAME": ODOO_USERNAME,
            "ODOO_API_KEY":  ODOO_API_KEY,
        }.items()
        if not v or v.startswith("your_")
    ]
    if missing:
        raise ValueError(
            f"Missing Odoo config: {', '.join(missing)}. "
            "Fill in odoo_config.env and restart the MCP server."
        )


def _authenticate() -> tuple:
    """Authenticate against Odoo and return (uid, models_proxy)."""
    _check_config()
    common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
    uid = common.authenticate(ODOO_DB, ODOO_USERNAME, ODOO_API_KEY, {})
    if not uid:
        raise ConnectionError(
            "Odoo authentication failed. "
            "Check ODOO_USERNAME and ODOO_API_KEY in odoo_config.env."
        )
    models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
    return uid, models


def _call(model: str, method: str, args: list, kwargs: dict = None):
    """Thin wrapper: authenticate then call execute_kw."""
    uid, models = _authenticate()
    return models.execute_kw(
        ODOO_DB, uid, ODOO_API_KEY, model, method, args, kwargs or {}
    )


# ---------------------------------------------------------------------------
# Tool: create_invoice
# ---------------------------------------------------------------------------


@mcp.tool()
def create_invoice(customer_name: str, amount: float, description: str) -> str:
    """
    Create a draft customer invoice in Odoo.

    Args:
        customer_name: Name of the customer (partial match supported)
        amount:        Invoice amount as a number (e.g. 1500.00)
        description:   Line item description for the invoice

    Returns:
        Invoice reference and direct URL, or error if customer not found.
    """
    try:
        # Search for customer
        partner_ids = _call("res.partner", "search",
            [[["name", "ilike", customer_name], ["customer_rank", ">", 0]]],
            {"limit": 1})

        if not partner_ids:
            # Retry without customer_rank filter (handles contacts not yet flagged)
            partner_ids = _call("res.partner", "search",
                [[["name", "ilike", customer_name]]],
                {"limit": 1})

        if not partner_ids:
            return (
                f"Customer '{customer_name}' not found.\n"
                "Use get_customer() to search, or create_customer() to add them."
            )

        partner_id   = partner_ids[0]
        partner_name = _call("res.partner", "read",
            [[partner_id]], {"fields": ["name"]})[0]["name"]

        # Create draft invoice
        invoice_id = _call("account.move", "create",
            [{
                "move_type": "out_invoice",
                "partner_id": partner_id,
                "invoice_line_ids": [(0, 0, {
                    "name":       description,
                    "quantity":   1,
                    "price_unit": amount,
                })],
            }])

        invoice = _call("account.move", "read",
            [[invoice_id]],
            {"fields": ["name", "amount_total", "state"]})[0]

        log.info(f"Invoice created: {invoice['name']} | {partner_name} | {amount}")

        return (
            f"INVOICE CREATED — Draft\n"
            f"Reference   : {invoice['name']}\n"
            f"Customer    : {partner_name}\n"
            f"Amount      : {invoice['amount_total']:,.2f}\n"
            f"Description : {description}\n"
            f"Status      : Draft (confirm in Odoo to send)\n"
            f"URL         : {ODOO_URL}/odoo/accounting/customer-invoices/{invoice_id}"
        )

    except Exception as e:
        log.error(f"create_invoice error: {e}")
        return f"ERROR: {e}"


# ---------------------------------------------------------------------------
# Tool: list_invoices
# ---------------------------------------------------------------------------


@mcp.tool()
def list_invoices(limit: int = 10) -> str:
    """
    List the most recent customer invoices.

    Args:
        limit: Maximum number of invoices to return (default 10)

    Returns:
        Table of invoices with date, customer, total, due amount, and status.
    """
    try:
        invoices = _call("account.move", "search_read",
            [[["move_type", "=", "out_invoice"], ["state", "!=", "cancel"]]],
            {
                "fields": ["name", "partner_id", "amount_total",
                           "amount_residual", "state", "payment_state",
                           "invoice_date"],
                "limit":  limit,
                "order":  "invoice_date desc, id desc",
            })

        if not invoices:
            return "No invoices found."

        _status = {
            "not_paid":   "UNPAID",
            "in_payment": "IN PAYMENT",
            "paid":       "PAID",
            "partial":    "PARTIAL",
            "reversed":   "REVERSED",
            "draft":      "DRAFT",
        }

        lines = [f"Recent Invoices ({len(invoices)} shown):\n"]
        lines.append(f"  {'Reference':<14} {'Date':<12} {'Customer':<28} {'Total':>10}  {'Due':>10}  Status")
        lines.append(f"  {'-'*14} {'-'*12} {'-'*28} {'-'*10}  {'-'*10}  {'-'*12}")

        for inv in invoices:
            partner   = inv["partner_id"][1] if inv["partner_id"] else "Unknown"
            inv_date  = inv.get("invoice_date") or "—"
            pstate    = inv.get("payment_state") or inv.get("state") or "?"
            status    = _status.get(pstate, pstate.upper())
            residual  = inv.get("amount_residual", 0)

            lines.append(
                f"  {inv['name']:<14} {inv_date:<12} {partner[:28]:<28} "
                f"{inv['amount_total']:>10,.2f}  {residual:>10,.2f}  {status}"
            )

        return "\n".join(lines)

    except Exception as e:
        log.error(f"list_invoices error: {e}")
        return f"ERROR: {e}"


# ---------------------------------------------------------------------------
# Tool: get_customer
# ---------------------------------------------------------------------------


@mcp.tool()
def get_customer(name: str) -> str:
    """
    Search for a customer in Odoo by name.

    Args:
        name: Customer name to search (partial/case-insensitive match)

    Returns:
        Customer details: ID, email, phone, address.
    """
    try:
        partners = _call("res.partner", "search_read",
            [[["name", "ilike", name]]],
            {
                "fields": ["id", "name", "email", "phone", "mobile",
                           "customer_rank", "supplier_rank",
                           "street", "city", "country_id"],
                "limit": 10,
            })

        if not partners:
            return f"No contacts found matching '{name}'."

        lines = [f"Found {len(partners)} result(s) for '{name}':\n"]

        for p in partners:
            country = p["country_id"][1] if p["country_id"] else ""
            tags = []
            if p["customer_rank"] > 0:
                tags.append("Customer")
            if p["supplier_rank"] > 0:
                tags.append("Vendor")

            lines.append(f"  ID      : {p['id']}")
            lines.append(f"  Name    : {p['name']}")
            lines.append(f"  Email   : {p.get('email') or '—'}")
            lines.append(f"  Phone   : {p.get('phone') or p.get('mobile') or '—'}")
            addr = " ".join(filter(None, [p.get("street"), p.get("city"), country]))
            lines.append(f"  Address : {addr or '—'}")
            lines.append(f"  Type    : {', '.join(tags) or 'Contact'}")
            lines.append("")

        return "\n".join(lines)

    except Exception as e:
        log.error(f"get_customer error: {e}")
        return f"ERROR: {e}"


# ---------------------------------------------------------------------------
# Tool: create_customer
# ---------------------------------------------------------------------------


@mcp.tool()
def create_customer(name: str, email: str, phone: str) -> str:
    """
    Create a new customer contact in Odoo.

    Args:
        name:  Full customer name
        email: Customer email address
        phone: Customer phone number

    Returns:
        Confirmation with new customer ID and Odoo URL.
    """
    try:
        # Check for exact duplicate
        existing = _call("res.partner", "search",
            [[["name", "=", name]]],
            {"limit": 1})

        if existing:
            return (
                f"Customer '{name}' already exists (ID: {existing[0]}).\n"
                f"Use get_customer('{name}') to view their details."
            )

        partner_id = _call("res.partner", "create",
            [{
                "name":          name,
                "email":         email,
                "phone":         phone,
                "customer_rank": 1,
            }])

        log.info(f"Customer created: {name} | {email} | ID: {partner_id}")

        return (
            f"CUSTOMER CREATED\n"
            f"ID    : {partner_id}\n"
            f"Name  : {name}\n"
            f"Email : {email}\n"
            f"Phone : {phone}\n"
            f"URL   : {ODOO_URL}/odoo/contacts/{partner_id}"
        )

    except Exception as e:
        log.error(f"create_customer error: {e}")
        return f"ERROR: {e}"


# ---------------------------------------------------------------------------
# Tool: get_accounting_summary
# ---------------------------------------------------------------------------


@mcp.tool()
def get_accounting_summary() -> str:
    """
    Get an accounting summary for the current month plus all-time overdue invoices.

    Returns:
        Totals for invoiced, paid, unpaid this month, and overdue amounts.
    """
    try:
        today      = date.today()
        first_day  = today.replace(day=1).strftime("%Y-%m-%d")
        today_str  = today.strftime("%Y-%m-%d")
        month_name = today.strftime("%B %Y")

        # This month's posted invoices
        invoices = _call("account.move", "search_read",
            [[
                ["move_type",    "=",  "out_invoice"],
                ["invoice_date", ">=", first_day],
                ["state",        "=",  "posted"],
            ]],
            {"fields": ["amount_total", "amount_residual", "payment_state"]})

        total_invoiced = sum(inv["amount_total"]    for inv in invoices)
        total_due      = sum(inv["amount_residual"] for inv in invoices)
        total_paid     = total_invoiced - total_due

        count_paid      = sum(1 for i in invoices if i.get("payment_state") == "paid")
        count_inpayment = sum(1 for i in invoices if i.get("payment_state") == "in_payment")
        count_partial   = sum(1 for i in invoices if i.get("payment_state") == "partial")
        count_unpaid    = sum(1 for i in invoices if i.get("payment_state") == "not_paid")

        # All-time overdue (past due date, still unpaid)
        overdue = _call("account.move", "search_read",
            [[
                ["move_type",        "=",  "out_invoice"],
                ["invoice_date_due", "<",  today_str],
                ["payment_state",    "in", ["not_paid", "partial"]],
                ["state",            "=",  "posted"],
            ]],
            {"fields": ["amount_residual"]})

        total_overdue = sum(inv["amount_residual"] for inv in overdue)

        sep = "=" * 42
        return (
            f"ACCOUNTING SUMMARY — {month_name}\n"
            f"{sep}\n"
            f"Total Invoiced   : {total_invoiced:>12,.2f}\n"
            f"Total Collected  : {total_paid:>12,.2f}\n"
            f"Total Outstanding: {total_due:>12,.2f}\n"
            f"{sep}\n"
            f"Invoice Breakdown ({len(invoices)} total):\n"
            f"  Paid            : {count_paid}\n"
            f"  In Payment      : {count_inpayment}\n"
            f"  Partial         : {count_partial}\n"
            f"  Unpaid          : {count_unpaid}\n"
            f"{sep}\n"
            f"OVERDUE (all-time, past due date):\n"
            f"  Count           : {len(overdue)}\n"
            f"  Amount Due      : {total_overdue:>12,.2f}\n"
        )

    except Exception as e:
        log.error(f"get_accounting_summary error: {e}")
        return f"ERROR: {e}"


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run()
