# Skill: WhatsApp Watcher

## What This Skill Does
Monitors WhatsApp Web for messages containing trigger keywords. Saves matched messages to `Needs_Action/` as markdown files for review and action.

## Script
`D:\Digital_FTE_FINALE\whatsapp_watcher.py`

---

## Trigger Phrases
Use this skill when the user says things like:
- "Check WhatsApp messages" / "What came in on WhatsApp?"
- "Start the WhatsApp watcher" / "Monitor WhatsApp"
- "Any urgent WhatsApp messages?" / "Process WhatsApp inbox"
- "Someone messaged about an invoice on WhatsApp"
- "Triage WhatsApp" / "Draft a reply to a WhatsApp contact"
- "What payment messages did we get on WhatsApp?"

---

## Input Format
- **WhatsApp Web** session (Playwright persistent Chromium context)
- Session stored in `whatsapp_session/` — first run requires QR scan
- Messages are captured only if they contain trigger keywords
- No manual input required — watcher runs autonomously

**Trigger keywords (case-insensitive):**
```
urgent, asap, invoice, payment, help, price, order
```

```yaml
# Each captured message file format:
---
source: whatsapp
contact: John Smith
timestamp: 2026-03-03T10:00:00
keyword: payment
status: needs_review
---

Message text here...
```

---

## Output Format
| Output | Location | Description |
|--------|----------|-------------|
| Captured messages | `Needs_Action/WHATSAPP_{contact}_{ts}.md` | One file per matched message |
| Drafted replies | `Pending_Approval/WHATSAPP_REPLY_{ts}.md` | Human sends manually |
| Processed messages | `Done/WHATSAPP_{contact}_{ts}.md` | After review |
| Rejected/spam | `Rejected/WHATSAPP_{contact}_{ts}.md` | Not actioned |
| Dedup tracker | `processed_wa.json` | Prevents duplicate capture |

---

## Dependencies
| Dependency | Purpose |
|------------|---------|
| `requirements_whatsapp.txt` | playwright==1.58.0 |
| `python -m playwright install chromium` | Browser binary |
| `whatsapp_session/` | Persistent browser session (auto-created) |
| Python 3.14+ | Requires playwright>=1.49.0 (greenlet 3.1.1+) |

---

## Error Handling
| Error | Action |
|-------|--------|
| QR code not scanned | Watcher opens visible browser — scan QR with phone, then session saves automatically |
| Session expired (logged out) | Delete `whatsapp_session/` folder, re-run, scan QR again |
| playwright not installed | Run `pip install -r requirements_whatsapp.txt && python -m playwright install chromium` |
| greenlet error on Python 3.14 | Upgrade: `pip install playwright==1.58.0` (needs greenlet>=3.1.1) |
| No messages matched | Keywords may not be present — check raw logs; adjust keywords in script if needed |
| Contact name contains special chars | File is still saved; name is sanitized automatically |
| Urgent message from unknown person | Save to `Pending_Approval/` and escalate — never action autonomously |

---

## How to Start the Watcher
```
python D:\Digital_FTE_FINALE\whatsapp_watcher.py
```
- Polls every **30 seconds**
- Saves matched messages as `Needs_Action/WHATSAPP_{contact}_{timestamp}.md`
- Tracks processed messages in `processed_wa.json` (no duplicates)
- Logs to `Logs/whatsapp_watcher_YYYY-MM-DD.log`
- First run: opens visible browser → scan QR code → session saved to `whatsapp_session/`
- Subsequent runs: headless (no window)

## Prerequisites
- `pip install -r requirements_whatsapp.txt`
- `python -m playwright install chromium`
- Python 3.14: requires `playwright>=1.49.0`

---

## How to Process WhatsApp Messages (Claude Actions)

### Triage by keyword
- **urgent / asap** → escalate immediately; notify human
- **invoice / payment** → check amount; if <$100 can action autonomously
- **price / order** → prepare quote or order confirmation
- **help** → draft a helpful response

### Draft a WhatsApp reply
Since direct WhatsApp sending isn't automated, draft a response as a note:
- Save reply text to `Pending_Approval/WHATSAPP_REPLY_{ts}.md`
- Human sends manually or approves for future automation

---

## Example Prompts

```
Check all WhatsApp messages in Needs_Action/ and tell me what needs urgent attention.
Sort by keyword: urgent first, then payment/invoice, then others.
```

```
Read Needs_Action/WHATSAPP_*.md files. For any payment-related messages,
check if the amount is under $100 and draft an appropriate response.
Save each draft to Pending_Approval/ for my review.
```

```
Process all WhatsApp messages in Needs_Action/. Categorize by keyword and priority.
Move FYI messages to Done/. Flag urgent ones with a one-line summary.
```

```
A WhatsApp message about an invoice came in. Read the latest WHATSAPP_*.md file
and prepare a professional reply. Save the reply to Pending_Approval/.
```

```
Start the WhatsApp watcher to monitor for new messages:
python D:\Digital_FTE_FINALE\whatsapp_watcher.py
```

---

## File Lifecycle
```
WhatsApp Web → Needs_Action/WHATSAPP_{contact}_{ts}.md → Done/ or Rejected/
```

## Logs
`Logs/whatsapp_watcher_YYYY-MM-DD.log`
