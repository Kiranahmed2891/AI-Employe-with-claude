# Skill: Odoo MCP Server

## What This Skill Does
Connects to Odoo Online at `https://giaic3.odoo.com` via XML-RPC and exposes accounting/CRM tools through an MCP server. Claude can create invoices, look up customers, and get financial summaries.

## Script
`D:\Digital_FTE_FINALE\odoo_mcp_server.py`

## Config
`D:\Digital_FTE_FINALE\odoo_config.env`
```
ODOO_URL=https://giaic3.odoo.com
ODOO_DB=your_database_name
ODOO_USERNAME=your@email.com
ODOO_API_KEY=your_api_key
```

---

## Trigger Phrases
Use this skill when the user says things like:
- "Create an invoice for [client]" / "Invoice [client] for $[amount]"
- "List all invoices" / "Show overdue invoices"
- "Look up customer [name]" / "Find [client] in Odoo"
- "Add a new customer" / "Create a customer record"
- "Get the accounting summary" / "What's our revenue this month?"
- "Compare invoices to our targets" / "Odoo accounting report"

---

## Input Format

### For `create_invoice`:
```
customer_name: string (must match or create a customer record first)
amount: number (e.g., 500.00)
description: string (e.g., "Website Development - March 2026")
```

### For `list_invoices`:
```
limit: integer (default 10, optional)
```

### For `get_customer` / `create_customer`:
```
name: string (search term or full name)
email: string (for create only)
phone: string (for create only, optional)
```

### For `get_accounting_summary`:
```
No input required
```

---

## Output Format
| Tool | Output |
|------|--------|
| `create_invoice` | Draft invoice ID + confirmation message; invoice appears in Odoo UI as Draft |
| `list_invoices` | Table: invoice #, customer, amount, status, due date |
| `get_customer` | Customer record: name, email, phone, Odoo partner ID |
| `create_customer` | New customer ID + confirmation |
| `get_accounting_summary` | Monthly revenue totals, overdue invoice count, total outstanding |

**Important:** `create_invoice` always creates a **draft**. Human must open Odoo UI and confirm to send.

---

## Dependencies
| Dependency | Purpose |
|------------|---------|
| `requirements_email_mcp.txt` (mcp>=1.0.0) | MCP server framework |
| `odoo_config.env` | Odoo URL, database, username, API key |
| `xmlrpc.client` | Built-in Python — no install needed |
| Claude Desktop MCP config | Must register `odoo_mcp_server.py` as an MCP server |
| Odoo API key | Generated in Odoo Settings → Users → API Keys |

---

## Error Handling
| Error | Action |
|-------|--------|
| `odoo_config.env` missing or wrong values | Update config file; check ODOO_DB matches your database name exactly |
| Authentication failed | Verify ODOO_USERNAME and ODOO_API_KEY; regenerate API key in Odoo |
| Customer not found | Use `create_customer` first, then `create_invoice` |
| Invoice amount ≥ $100 | Creates draft only — always requires human confirmation per Company_Handbook.md |
| MCP server not connected | Check Claude Desktop config; restart Claude Desktop |
| XML-RPC timeout | Odoo server may be slow; retry once; check Odoo Online status |
| Duplicate customer | `get_customer` returns all matches — pick the correct one before invoicing |

---

## MCP Server Setup (Claude Desktop)
Add to `%APPDATA%\Claude\claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "odoo": {
      "command": "python",
      "args": ["D:\\Digital_FTE_FINALE\\odoo_mcp_server.py"]
    }
  }
}
```
Restart Claude Desktop after adding.

---

## Available Tools

### `create_invoice(customer_name, amount, description)`
Creates a **draft** invoice in Odoo. Does NOT send — human must confirm in Odoo UI.
```
Create an invoice for John Smith for $500 for "Website Development - March 2026"
```

### `list_invoices(limit=10)`
Returns the most recent invoices with status, amount, and due date.
```
Show me the last 10 invoices.
```

### `get_customer(name)`
Searches for a customer by name in Odoo.
```
Look up customer "Acme Corp" in Odoo.
```

### `create_customer(name, email, phone)`
Creates a new customer/contact in Odoo.
```
Create a new customer: Sarah Johnson, sarah@example.com, +1-555-0100
```

### `get_accounting_summary()`
Returns monthly revenue totals and overdue invoice count.
```
Give me the accounting summary for this month.
```

---

## Example Prompts

```
Create a draft invoice for Acme Corp for $1,200 for "Monthly AI Employee Services - March 2026"
Then confirm the invoice ID so I can open it in Odoo to send.
```

```
List all invoices. Identify which are overdue, calculate the total outstanding amount,
and flag any that are more than 30 days past due.
```

```
Check if we have a customer named "John Doe" in Odoo. If not, create them
with email john@example.com. Then create a $500 invoice for "Consulting - March 2026".
```

```
Get the accounting summary and compare it to our revenue targets in Business_Goals.md.
Tell me if we're on track for the month.
```

```
Read Accounting/Current_Month.md and create Odoo draft invoices for any clients
listed there that don't have a matching invoice in Odoo yet.
```

---

## Notes
- `create_invoice` creates **draft only** — always requires human confirmation in Odoo UI before sending
- Invoices ≥ $100 follow the payment threshold rule from Company_Handbook.md
- See `README_ODOO_MCP.txt` for API key generation steps

## Logs
`Logs/odoo_mcp_YYYY-MM-DD.log`
