# Skill: Gmail Watcher

## What This Skill Does
Monitors Gmail for unread+important emails and saves them to `Needs_Action/` as markdown files. Also processes, categorizes, and drafts responses to those emails.

## Script
`D:\Digital_FTE_FINALE\gmail_watcher.py`

---

## Trigger Phrases
Use this skill when the user says things like:
- "Check my emails" / "What emails came in?"
- "Monitor Gmail" / "Start the email watcher"
- "Process new emails" / "Read my inbox"
- "Are there any important emails?" / "What needs email attention?"
- "Categorize my emails" / "Triage the inbox"
- "Draft a reply to [sender]"

---

## Input Format
- **Gmail account** (OAuth via `credentials.json` + `token.json`)
- Filters: unread + IMPORTANT label only
- No manual input required — watcher runs autonomously
- To process manually: files already in `Needs_Action/EMAIL_*.md`

```yaml
# Each captured email file format:
---
id: gmail_message_id
from: sender@example.com
subject: Email Subject Here
date: 2026-03-03 10:00:00
labels: INBOX, IMPORTANT
status: needs_review
---

Email body text here...
```

---

## Output Format
| Output | Location | Description |
|--------|----------|-------------|
| Captured emails | `Needs_Action/EMAIL_{gmail_id}.md` | One file per email |
| Drafted replies | `Needs_Action/EMAIL_DRAFT_{ts}.md` | Via email MCP skill |
| Send queue | `Pending_Approval/SEND_EMAIL_{ts}.md` | Awaiting human approval |
| Processed emails | `Done/EMAIL_{id}.md` or `Rejected/EMAIL_{id}.md` | After review |
| Dedup tracker | `processed_ids.json` | Prevents duplicate capture |

---

## Dependencies
| Dependency | Purpose |
|------------|---------|
| `requirements.txt` | google-auth, google-api-python-client |
| `credentials.json` | Google OAuth client credentials (user-provided) |
| `token.json` | Auto-generated on first OAuth run |
| `email` skill (MCP) | To draft and queue replies |
| `email_mcp_server.py` | Must be running in Claude Desktop for `draft_email` / `send_email` |

---

## Error Handling
| Error | Action |
|-------|--------|
| `credentials.json` missing | Tell user to download from Google Cloud Console → OAuth 2.0 Clients |
| `token.json` expired | Delete `token.json` and re-run — browser opens for re-auth |
| Gmail API quota exceeded | Wait and retry; check Google Cloud Console quota |
| Email file unreadable | Skip and log; do not crash the watcher |
| No emails in Needs_Action/ | Confirm watcher is running; check `Logs/gmail_watcher_*.log` |
| Reply requires human decision (legal/compliance/unknown vendor) | Save to `Pending_Approval/` — never draft autonomously |

---

## How to Start the Watcher
```
python D:\Digital_FTE_FINALE\gmail_watcher.py
```
- Polls every **120 seconds**
- Saves each email as `Needs_Action/EMAIL_{gmail_id}.md`
- Tracks processed IDs in `processed_ids.json` (no duplicates)
- Logs to `Logs/gmail_watcher_YYYY-MM-DD.log`
- First run: opens browser for OAuth consent → saves `token.json`

## Prerequisites
- `credentials.json` must exist in vault root (from Google Cloud Console)
- `token.json` auto-generated on first run
- `pip install -r requirements.txt`

---

## How to Process Emails (Claude Actions)

### Read all pending emails
```
Read all files matching Needs_Action/EMAIL_*.md and summarize what needs action.
```

### Categorize emails
Read each `EMAIL_*.md` and sort into:
- **Urgent** — payment requests, legal, time-sensitive
- **Reply needed** — questions, client messages
- **FYI only** — newsletters, receipts, notifications
- **Spam/ignore** — move to Rejected/

### Draft a reply
Use the `email` MCP skill (email_mcp_server.py):
```
Draft a reply to [sender] about [topic]. Save it as a draft.
```
This creates `Needs_Action/EMAIL_DRAFT_{ts}.md` for review.

### Send a reply (HITL)
```
Prepare an email to [sender], subject "[subject]", body "[body]". Queue for approval.
```
This creates `Pending_Approval/SEND_EMAIL_{ts}.md`. A human must move it to `Approved/` before it sends.

---

## Example Prompts

```
Check all emails in Needs_Action/ and tell me what needs my attention today.
Summarize each email in one line: sender, subject, urgency level.
```

```
Read Needs_Action/EMAIL_*.md files. Categorize each as urgent, reply-needed, or FYI.
Update the status field in each file accordingly.
```

```
Read the email from Needs_Action/EMAIL_abc123.md and draft a professional reply.
Queue it for my approval in Pending_Approval/.
```

```
Process all emails in Needs_Action/. For FYI-only emails, move them to Done/.
For emails needing a reply, draft responses and save to Pending_Approval/.
```

```
Start the Gmail watcher to monitor for new emails:
python D:\Digital_FTE_FINALE\gmail_watcher.py
```

---

## File Lifecycle
```
Gmail → Needs_Action/EMAIL_{id}.md → (reviewed) → Done/EMAIL_{id}.md
                                               ↘ Rejected/EMAIL_{id}.md
```

## Logs
`Logs/gmail_watcher_YYYY-MM-DD.log`
