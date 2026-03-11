================================================================================
 ODOO MCP SERVER SETUP GUIDE
 odoo_mcp_server.py — AI Employee Vault
================================================================================

OVERVIEW
--------
MCP server that connects Claude to your Odoo Online instance at:
  https://giaic3.odoo.com

Tools exposed:
  create_invoice(customer_name, amount, description)  → draft invoice
  list_invoices(limit=10)                             → recent invoices
  get_customer(name)                                  → search contacts
  create_customer(name, email, phone)                 → new contact
  get_accounting_summary()                            → monthly + overdue totals

================================================================================
STEP 1 — Generate Your Odoo API Key
================================================================================

1. Log in to https://giaic3.odoo.com

2. Click your profile avatar (top-right corner)
   → Select "My Profile"  (or "Preferences" in some versions)

3. Click the "Account Security" tab (or scroll to "API Keys" section)

4. Under "API Keys" → click "New API Key"

5. Enter a label: AI Employee  (or any name you like)

6. Click "Generate Key"

7. COPY THE KEY IMMEDIATELY — it is shown only once and cannot be retrieved later.
   It looks like: 123a456b789c...  (long alphanumeric string)

8. If you lose it, just delete it and generate a new one.

================================================================================
STEP 2 — Fill in odoo_config.env
================================================================================

Open D:\Digital_FTE_FINALE\odoo_config.env and replace the placeholder values:

   ODOO_URL=https://giaic3.odoo.com        ← already set, do not change
   ODOO_DB=giaic3                           ← already set, do not change
   ODOO_USERNAME=your_email@example.com     ← your Odoo login email
   ODOO_API_KEY=your_api_key_here           ← paste the key from Step 1

Example after filling in:
   ODOO_URL=https://giaic3.odoo.com
   ODOO_DB=giaic3
   ODOO_USERNAME=admin@giaic3.com
   ODOO_API_KEY=d3a4f2b1c9e8...

Save the file. Do NOT add quotes around values.

================================================================================
STEP 3 — Install Dependencies
================================================================================

Only one package is needed (xmlrpc.client is built into Python):

   pip install mcp

If you have already installed it for the Email MCP Server, skip this step.

================================================================================
STEP 4 — Test the Connection
================================================================================

Run this one-liner in a terminal to verify your credentials work:

   python -c "
import os
with open('D:/Digital_FTE_FINALE/odoo_config.env') as f:
    for line in f:
        if '=' in line and not line.startswith('#'):
            k,_,v = line.partition('=')
            os.environ[k.strip()] = v.strip()
import xmlrpc.client
c = xmlrpc.client.ServerProxy(os.environ['ODOO_URL'] + '/xmlrpc/2/common')
uid = c.authenticate(os.environ['ODOO_DB'], os.environ['ODOO_USERNAME'], os.environ['ODOO_API_KEY'], {})
print('SUCCESS — User ID:', uid) if uid else print('FAILED — check username and API key')
"

Expected output:
   SUCCESS — User ID: 2

If you see FAILED:
   → Re-check ODOO_USERNAME (must be your login email, not display name)
   → Re-check ODOO_API_KEY (regenerate in Odoo if unsure)
   → Make sure you are not using your regular password — it must be an API key

================================================================================
STEP 5 — Configure Claude Desktop
================================================================================

Add to:  %APPDATA%\Claude\claude_desktop_config.json

{
  "mcpServers": {
    "email": {
      "command": "python",
      "args": ["D:\\Digital_FTE_FINALE\\email_mcp_server.py"]
    },
    "odoo": {
      "command": "python",
      "args": ["D:\\Digital_FTE_FINALE\\odoo_mcp_server.py"]
    }
  }
}

Restart Claude Desktop. The Odoo tools will appear in the tools list.

================================================================================
USING THE TOOLS
================================================================================

LIST RECENT INVOICES:
  "Show me the last 10 invoices"
  "List invoices"

CREATE AN INVOICE:
  "Create an invoice for John Smith for $500 for web design services"
  → Draft invoice created → confirm it in Odoo to lock and send

FIND A CUSTOMER:
  "Find customer Ahmed"
  "Search for Karachi Trading Co"

CREATE A CUSTOMER:
  "Add new customer: Sara Khan, sara@example.com, +923001234567"

GET MONTHLY SUMMARY:
  "Give me the accounting summary for this month"
  "How much is outstanding this month?"

================================================================================
NOTES ON CREATE_INVOICE
================================================================================

- Invoices are created as DRAFT — they are NOT sent to the customer automatically.
- To confirm and send:
    Log in to https://giaic3.odoo.com → Accounting → Customer Invoices
    → Click the invoice → Click "Confirm" → Click "Send & Print"

- If the customer name is ambiguous (multiple matches), the first match is used.
  Use get_customer() first to verify the exact name before creating an invoice.

================================================================================
FILE REFERENCE
================================================================================

   odoo_mcp_server.py    — MCP server (add to Claude Desktop config)
   odoo_config.env       — Your Odoo credentials (fill in once, keep private)
   Logs/odoo_mcp_*.log   — Daily log files

================================================================================
SECURITY NOTES
================================================================================

- odoo_config.env contains your API key. Do NOT commit it to git or share it.
- The API key gives full access to Odoo as your user. Treat it like a password.
- To revoke access: Odoo → My Profile → API Keys → Delete the key.
- A revoked key immediately stops working — the MCP server will return auth errors.

================================================================================
TROUBLESHOOTING
================================================================================

"Missing Odoo config" error
   → odoo_config.env values still say "your_email" or "your_api_key_here"
   → Fill in the actual values and restart Claude Desktop

"Odoo authentication failed"
   → API key is wrong or expired — regenerate in Odoo and update odoo_config.env
   → ODOO_USERNAME must be your email address (not your display name)

"Customer not found"
   → Use get_customer() to search and confirm the exact name in Odoo
   → The search is case-insensitive partial match — try a shorter name

"xmlrpc.client.Fault" errors
   → Usually means a required field is missing in Odoo
   → For invoices: ensure the customer has a valid pricelist/currency set in Odoo

MCP server not showing in Claude Desktop
   → Verify paths in claude_desktop_config.json use double backslashes \\
   → Test manually: python D:\Digital_FTE_FINALE\odoo_mcp_server.py
   → Check for Python errors before adding to Claude Desktop

================================================================================
