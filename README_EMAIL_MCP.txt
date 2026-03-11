================================================================================
 EMAIL MCP SERVER SETUP GUIDE FOR WINDOWS
 email_mcp_server.py + email_approval_watcher.py — AI Employee Vault
================================================================================

OVERVIEW
--------
The Email MCP Server exposes three tools to any MCP-compatible AI client
(Claude Desktop, Claude Code, etc.):

  send_email(to, subject, body, cc="")
      SAFE: Creates Pending_Approval/SEND_EMAIL_{timestamp}.md
      NEVER sends email directly. Requires human approval first.

  draft_email(to, subject, body)
      Saves a draft to Needs_Action/EMAIL_DRAFT_{timestamp}.md

  list_drafts()
      Returns all email drafts saved in Needs_Action/

APPROVAL WORKFLOW (send_email safety design):
  1. AI calls send_email → approval file created in Pending_Approval/
  2. You review the file content (to, subject, body)
  3. Move the file to Approved/ when ready to send
  4. email_approval_watcher.py detects it → sends via Gmail → archives to Done/

The AI CANNOT skip this workflow. send_email() only writes files — it never
calls the Gmail API. Only email_approval_watcher.py can send email, and only
when YOU move the file to Approved/.

================================================================================
STEP 1 — Install dependencies
================================================================================

Run in D:\Digital_FTE_FINALE:

   pip install -r requirements_email_mcp.txt

NOTE: The google-auth packages are already installed if you set up gmail_watcher.
If not, this command installs everything including the mcp package.

================================================================================
STEP 2 — Authorize Gmail Send Permission (First Run Only)
================================================================================

The approval watcher needs a SEPARATE Gmail authorization for sending email.
This is a different token from gmail_watcher.py (read-only vs. send).

Run:

   python email_approval_watcher.py

A browser window will open asking you to authorize:
   "Send email on your behalf"

Grant access. The token is saved to:
   D:\Digital_FTE_FINALE\token_send.json

You will NOT need to authorize again unless:
   - You delete token_send.json
   - Google revokes the token (rare, after ~6 months of inactivity)

NOTE: credentials.json must already exist in D:\Digital_FTE_FINALE.
      This is the same file used by gmail_watcher.py — no need to download again.
      If you don't have it yet, see README_GMAIL_SETUP.txt Step 1–3.

================================================================================
STEP 3 — Configure Claude Desktop (MCP Client)
================================================================================

To use the email tools inside Claude Desktop, add this to the config file:

   %APPDATA%\Claude\claude_desktop_config.json

{
  "mcpServers": {
    "email": {
      "command": "python",
      "args": ["D:\\Digital_FTE_FINALE\\email_mcp_server.py"]
    }
  }
}

Then restart Claude Desktop. The send_email, draft_email, and list_drafts
tools will appear automatically in the tools list.

================================================================================
STEP 4 — Run the Approval Watcher
================================================================================

Keep this running in a separate terminal to automatically send approved emails:

   python email_approval_watcher.py

Option B: Create a batch file email_approval_watcher.bat:
   @echo off
   python D:\Digital_FTE_FINALE\email_approval_watcher.py
   pause

Option C: Schedule with Windows Task Scheduler
   1. Open Task Scheduler (search Start menu)
   2. Create Basic Task → name it "Email Approval Watcher"
   3. Trigger: At startup (or daily)
   4. Action: Start a program
      Program: python
      Arguments: D:\Digital_FTE_FINALE\email_approval_watcher.py
      Start in: D:\Digital_FTE_FINALE
   5. Finish

================================================================================
HOW TO USE THE TOOLS
================================================================================

In Claude Desktop (or any MCP client that supports this server):

REQUEST SENDING AN EMAIL:
  You: "Send an email to john@example.com, subject 'Meeting Tomorrow',
        body 'Hi John, confirming our meeting at 2pm tomorrow.'"

  AI calls: send_email(to="john@example.com", ...)
  Result:   Approval file created at Pending_Approval/SEND_EMAIL_*.md

  YOU THEN:
    1. Open the file in Pending_Approval/ and verify the content
    2. Move the file to Approved/ when satisfied
    3. email_approval_watcher.py sends the email and archives to Done/

SAVE A DRAFT:
  You: "Draft an email to sarah@company.com about the Q1 report"
  AI calls: draft_email(...)
  Result:   Draft saved to Needs_Action/EMAIL_DRAFT_*.md

LIST DRAFTS:
  You: "What email drafts do I have?"
  AI calls: list_drafts()
  Result:   Returns list with to/subject/created for each draft

================================================================================
APPROVAL FILE FORMAT
================================================================================

Pending_Approval/SEND_EMAIL_{timestamp}.md looks like:

   ---
   to: "recipient@example.com"
   subject: "Email Subject"
   cc: ""
   created: "2026-02-27 12:00:00"
   status: pending
   ---

   **To:** recipient@example.com
   **Subject:** Email Subject
   **CC:** (none)
   **Created:** 2026-02-27 12:00:00

   ---

   **Email Body:**

   [body content here]

   ---

   _This file is awaiting human approval._
   _Move to Approved/ to send, or Rejected/ to discard._

To APPROVE: Move file to Approved/
To REJECT:  Move file to Rejected/ (file is kept as a record, never deleted)

================================================================================
FILE REFERENCE
================================================================================

   email_mcp_server.py           — MCP server (runs via Claude Desktop)
   email_approval_watcher.py     — Approval watcher (run separately, keep running)
   requirements_email_mcp.txt    — Python dependencies
   token_send.json               — Gmail send OAuth token (auto-created on first run)
   credentials.json              — Gmail OAuth credentials (shared with gmail_watcher)
   Pending_Approval/SEND_EMAIL_* — Approval files awaiting human review
   Approved/SEND_EMAIL_*         — Moved here by human → triggers sending
   Done/EMAIL_SENT_*             — Archive of successfully sent emails
   Rejected/SEND_EMAIL_*         — Discarded or invalid approval files
   Logs/email_mcp_{date}.log     — Daily log (shared by server and watcher)

================================================================================
TROUBLESHOOTING
================================================================================

"No module named 'mcp'"
   → Run: pip install -r requirements_email_mcp.txt

"credentials.json not found"
   → Same credentials.json used by gmail_watcher.py
   → See README_GMAIL_SETUP.txt Step 1–3 to create it

"token_send.json not found" or authorization error
   → Run: python email_approval_watcher.py
   → This triggers the OAuth browser flow and saves token_send.json

Approval watcher fails to send email
   → Check Logs/email_mcp_{today}.log for the specific error
   → Verify the 'to' address in the approval file is a valid email
   → Check that token_send.json has gmail.send scope (not just gmail.readonly)
      If unsure, delete token_send.json and re-run to re-authorize

File moves to Rejected/ automatically
   → The 'to', 'subject', or body field is missing from the approval file
   → Open the Rejected/ file to inspect, then recreate via send_email tool

"mcp server not showing in Claude Desktop"
   → Verify the path in claude_desktop_config.json uses double backslashes
   → Restart Claude Desktop completely after editing the config
   → Check that 'python' is on your PATH (test: python --version in terminal)

================================================================================
SECURITY NOTES
================================================================================

- token_send.json grants permission to SEND EMAIL from your Gmail account.
  Do NOT share, move to another PC, or upload it anywhere.

- The AI cannot send email without your explicit approval. The safety rule
  is enforced in code: send_email() only writes files, never calls Gmail API.

- If token_send.json is compromised, revoke access at:
  Google Account → Security → Third-party apps with account access
  → Find "AI Employee" or your app name → Revoke access

- Always review Pending_Approval/ files before moving to Approved/.
  The AI generates the content but you have final authority over what is sent.

================================================================================
