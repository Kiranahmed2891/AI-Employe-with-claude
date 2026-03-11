# Skill: Email MCP Server

## What This Skill Does
Exposes email tools via MCP for Claude to draft and queue emails for sending. **Emails are NEVER sent automatically** — every send request creates an approval file that a human must approve first.

## Scripts
- `D:\Digital_FTE_FINALE\email_mcp_server.py` — MCP server (tools)
- `D:\Digital_FTE_FINALE\email_approval_watcher.py` — Polls `Approved/` and sends approved emails via Gmail API

---

## Trigger Phrases
Use this skill when the user says things like:
- "Send an email to [person]" / "Draft an email"
- "Queue an email for approval" / "Write an email to [client]"
- "Reply to this email" / "Respond to [sender]"
- "List my email drafts" / "What emails are queued?"
- "Start the email approval watcher"
- "Email [contact] about [topic]"

---

## Input Format

### For `send_email` / `draft_email`:
```
Required: to (email address), subject (string), body (string)
Optional: cc (email address)
```

### For processing replies:
- Source email file at `Needs_Action/EMAIL_{id}.md` — read it first, then call `draft_email` or `send_email`

### For `list_drafts`:
- No input needed — reads all `EMAIL_DRAFT_*.md` from `Needs_Action/`

---

## Output Format
| Output | Location | Description |
|--------|----------|-------------|
| Send queue | `Pending_Approval/SEND_EMAIL_{ts}.md` | Awaiting human move to `Approved/` |
| Drafts | `Needs_Action/EMAIL_DRAFT_{ts}.md` | For editing before sending |
| Sent emails | `Done/SEND_EMAIL_{ts}.md` | After approval watcher fires |
| Draft list | Returned as text by `list_drafts()` | Shows filenames + subjects |

---

## Dependencies
| Dependency | Purpose |
|------------|---------|
| `requirements_email_mcp.txt` | mcp>=1.0.0 + google-auth packages |
| `token_send.json` | Gmail send scope OAuth token (separate from read token) |
| `token.json` | Gmail read scope (used by gmail_watcher, not this skill) |
| Claude Desktop MCP config | `%APPDATA%\Claude\claude_desktop_config.json` |
| `gmail` skill | To receive emails that need replies |
| `email_approval_watcher.py` | Must be running to auto-send approved emails |

---

## Error Handling
| Error | Action |
|-------|--------|
| `token_send.json` missing | Run email_approval_watcher.py once — it triggers OAuth for gmail.send scope |
| MCP server not connected | Check Claude Desktop config; restart Claude Desktop after config change |
| Email not sent after approval | Verify `email_approval_watcher.py` is running; check `Logs/email_mcp_*.log` |
| Email address invalid | Validate format before calling `send_email`; do not queue invalid emails |
| Email contains sensitive data (legal/financial ≥$100) | Move to `Pending_Approval/` and flag — never send autonomously |
| Attachment needed | This skill handles text-only emails; note attachment requirement in draft for human follow-up |

---

## MCP Server Setup (Claude Desktop)
Add to `%APPDATA%\Claude\claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "email": {
      "command": "python",
      "args": ["D:\\Digital_FTE_FINALE\\email_mcp_server.py"]
    }
  }
}
```
Restart Claude Desktop after adding.

---

## Available Tools

### `send_email(to, subject, body, cc="")`
**Does NOT send immediately.** Creates `Pending_Approval/SEND_EMAIL_{timestamp}.md`.
Human moves file to `Approved/` → `email_approval_watcher.py` sends it via Gmail API.
```
Send an email to client@example.com, subject "Invoice #001", body "Please find attached..."
```

### `draft_email(to, subject, body)`
Saves a draft to `Needs_Action/EMAIL_DRAFT_{timestamp}.md` for review and editing.
```
Draft an email to supplier@example.com asking for a quote on office supplies.
```

### `list_drafts()`
Returns all `EMAIL_DRAFT_*.md` files currently in `Needs_Action/`.
```
List all my email drafts.
```

---

## Start the Approval Watcher
```
python D:\Digital_FTE_FINALE\email_approval_watcher.py
```
- Polls `Approved/` every 10 seconds
- When it finds `SEND_EMAIL_*.md`, sends via Gmail API (uses `token_send.json`)
- Moves sent file to `Done/`

## Prerequisites
- `pip install -r requirements_email_mcp.txt`
- `token_send.json` — Gmail send scope token (separate from `token.json` which is read-only)
- See `README_EMAIL_MCP.txt` for full OAuth setup

---

## Approval Workflow
```
send_email() called
    ↓
Pending_Approval/SEND_EMAIL_{ts}.md  (human reviews)
    ↓ human moves to Approved/
email_approval_watcher.py sends it
    ↓
Done/SEND_EMAIL_{ts}.md
```

---

## Example Prompts

```
Draft a follow-up email to john@example.com about the invoice we sent last week.
Subject: "Following up on Invoice #002". Save as a draft for my review.
```

```
Queue an email to the team announcing that AI automation is now handling email triage.
Put it in Pending_Approval/ for my review before sending.
```

```
List all email drafts in Needs_Action/ and tell me which ones are ready to send.
For each one, show the recipient, subject, and first 2 lines of the body.
```

```
Read the email in Needs_Action/EMAIL_abc123.md and draft a professional reply.
Queue the reply for my approval in Pending_Approval/.
```

```
Start the email approval watcher to auto-send approved emails:
python D:\Digital_FTE_FINALE\email_approval_watcher.py
```

---

## File Locations
| File | Location |
|------|----------|
| Send queue | `Pending_Approval/SEND_EMAIL_{ts}.md` |
| Drafts | `Needs_Action/EMAIL_DRAFT_{ts}.md` |
| Sent | `Done/SEND_EMAIL_{ts}.md` |
| Received emails | `Needs_Action/EMAIL_{gmail_id}.md` |

## Logs
`Logs/email_mcp_YYYY-MM-DD.log`
