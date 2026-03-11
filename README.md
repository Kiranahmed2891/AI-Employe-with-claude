# Personal AI Employee — Digital FTE 🤖

> **Your life and business on autopilot. Local-first, agent-driven, human-in-the-loop.**

---

## Tier Achieved: Gold 🥇

**Hackathon:** Personal AI Employee Hackathon 0 — Building Autonomous FTEs in 2026
**Submitted by:** GIAIC Faculty/Student

> *"Think of it as hiring a senior employee who figures out how to solve the problems."*

---

## What This Does

A Digital FTE (Full-Time Equivalent) is an AI agent built, hired, and priced as if it were a human employee. This vault is a fully autonomous AI business assistant that monitors Gmail and WhatsApp 24/7, drafts and queues replies, posts to LinkedIn/Facebook/Instagram, creates Odoo invoices, and delivers a Monday Morning CEO Briefing — all without waiting to be asked.

Every action that touches the outside world (sending emails, posting content, creating invoices) goes through a mandatory Human-in-the-Loop approval gate. The agent works; the human decides.

---

## Architecture

```
╔══════════════════════════════════════════════════════════════════════╗
║                    DIGITAL FTE ARCHITECTURE                          ║
╠══════════════════════════════════════════════════════════════════════╣
║                                                                      ║
║  EXTERNAL SOURCES          PERCEPTION LAYER                          ║
║  ─────────────────         ────────────────────────────────          ║
║  📧 Gmail          ──►     gmail_watcher.py   (every 120s)           ║
║  💬 WhatsApp       ──►     whatsapp_watcher.py (every 30s)           ║
║  🏢 Odoo ERP       ──►     odoo_mcp_server.py  (on-demand)           ║
║                            │                                         ║
║                            ▼                                         ║
║                    ┌───────────────────┐                             ║
║                    │   VAULT LAYER     │  ◄── The Brain's Memory     ║
║                    │  (Markdown Files) │                             ║
║                    │                  │                             ║
║                    │  Needs_Action/   │  ← New items land here      ║
║                    │  Pending_Approv/ │  ← Awaiting human sign-off  ║
║                    │  Approved/       │  ← Human-approved actions   ║
║                    │  Done/           │  ← Completed archive        ║
║                    │  Plans/          │  ← Task state files         ║
║                    │  Briefings/      │  ← CEO reports              ║
║                    │  Accounting/     │  ← Financial records        ║
║                    └────────┬──────────┘                             ║
║                             │                                        ║
║                             ▼                                        ║
║                    REASONING LAYER                                   ║
║                    ─────────────────────────────────────             ║
║                    🧠 Claude Code  +  10 Agent Skills                ║
║                    🔄 Ralph Wiggum Loop (Stop hook)                   ║
║                       → Reads vault → Plans → Acts → Logs            ║
║                             │                                        ║
║                    ┌────────▼──────────────────────────┐             ║
║                    │   HUMAN-IN-THE-LOOP GATE  👤       │             ║
║                    │   Payments ≥ $100 / Emails /       │             ║
║                    │   Posts / Invoices                 │             ║
║                    └────────┬──────────────────────────┘             ║
║                             │                                        ║
║                             ▼                                        ║
║                    ACTION LAYER                                      ║
║                    ─────────────────────────────────────             ║
║                    📤 email_mcp_server.py    → Send emails           ║
║                    🔗 linkedin_poster.py     → LinkedIn posts        ║
║                    📘 facebook_playwright    → Facebook Page         ║
║                    📸 instagram_playwright   → Instagram feed/story  ║
║                    💼 odoo_mcp_server.py     → Draft invoices        ║
║                    📊 weekly_ceo_briefing.py → Monday report         ║
║                                                                      ║
╚══════════════════════════════════════════════════════════════════════╝
```

---

## Features Built

| Feature | Status | Description |
|---------|--------|-------------|
| **Gmail Watcher** | ✅ | Polls Gmail every 120s; saves unread+important emails to `Needs_Action/` |
| **WhatsApp Watcher** | ✅ | Monitors WhatsApp Web every 30s for keyword-matched messages |
| **LinkedIn Auto-Post** | ✅ | Playwright browser automation; HITL approval before posting |
| **Facebook Auto-Post** | ✅ | Playwright automation to Facebook Page; full session management |
| **Instagram Auto-Post** | ✅ | Feed posts (image) + Story posts (Pillow auto-generated 1080×1920) |
| **Email MCP Server (HITL)** | ✅ | FastMCP server: draft, queue, and send emails with approval workflow |
| **Odoo ERP Integration** | ✅ | XML-RPC MCP: create invoices, manage customers, accounting summary |
| **Weekly CEO Briefing** | ✅ | Claude API reads entire vault → generates Monday morning business report |
| **Ralph Wiggum Loop** | ✅ | Stop hook pattern: keeps Claude iterating until task is fully complete |
| **10 Agent Skills** | ✅ | Each capability packaged as a SKILL.md with triggers, I/O, error handling |
| **Windows Task Scheduler** | ✅ | CEO briefing auto-runs every Sunday 9PM via registered scheduled task |
| **Vault Folder Structure** | ✅ | Inbox / Needs_Action / Plans / Done / Pending_Approval / Approved / Rejected |
| **Company Handbook** | ✅ | Rules of engagement: $100 threshold, working hours, escalation policy |
| **.gitignore + Security** | ✅ | All credentials, tokens, and sessions excluded from version control |

---

## Human vs Digital FTE

| Feature | Human FTE | This Digital FTE |
|---------|-----------|-----------------|
| Availability | 40 hours / week | 168 hours / week (24/7) |
| Monthly Cost | $4,000 – $8,000+ | ~$500 – $2,000 |
| Ramp-up Time | 3 – 6 months | Instant (via SKILL.md) |
| Consistency | Variable (85–95%) | Predictable (99%+ consistency) |
| Scaling | Linear (hire more people) | Exponential (instant duplication) |
| Cost per Task | ~$3.00 – $6.00 | ~$0.25 – $0.50 |
| Annual Hours | ~2,000 hours | ~8,760 hours |

---

## Tech Stack

| Component | Tool | Purpose |
|-----------|------|---------|
| **Reasoning Engine** | Claude Code (claude-sonnet-4-6) | Reads vault, plans, acts, writes reports |
| **Memory / Dashboard** | Local Markdown files | Persistent vault: tasks, logs, briefs, accounting |
| **Gmail Monitoring** | Python + Google API v1 | OAuth 2.0 polling for unread+important emails |
| **WhatsApp Monitoring** | Playwright 1.58.0 + Chromium | Persistent browser session, keyword detection |
| **LinkedIn Posting** | Playwright 1.58.0 + Chromium | Browser automation, persistent login session |
| **Facebook Posting** | Playwright 1.58.0 + Chromium | Browser automation to Facebook Page |
| **Instagram Posting** | Playwright 1.58.0 + Pillow | Feed posts + auto-generated Story images |
| **Email Sending** | FastMCP + Gmail API (send scope) | MCP tools: draft_email, send_email, list_drafts |
| **ERP / Accounting** | Odoo Online + XML-RPC + FastMCP | create_invoice, list_invoices, get_customer |
| **CEO Briefing** | anthropic SDK (claude-sonnet-4-6) | Reads vault, calls Claude API, generates report |
| **Loop Persistence** | Ralph Wiggum (Stop hook) | Prevents Claude from stopping mid-task |
| **Agent Skills** | Claude Code SKILL.md format | 10 skills with trigger phrases, I/O, error handling |
| **Scheduling** | Windows Task Scheduler | Weekly CEO briefing every Sunday 9PM |
| **Version Control** | Git + .gitignore | Vault versioned; secrets excluded |

---

## Vault Folder Structure

```
D:\Digital_FTE_FINALE\
│
├── 📁 Inbox/                    # Raw incoming items
├── 📁 Needs_Action/             # Emails, WhatsApp, social drafts awaiting review
├── 📁 Pending_Approval/         # Actions queued for human sign-off
├── 📁 Approved/                 # Human-approved (auto-processed by watchers)
├── 📁 Rejected/                 # Declined items (never deleted)
├── 📁 Done/                     # Completed archive
├── 📁 Plans/                    # Ralph task state files
├── 📁 Briefings/                # Weekly CEO briefing reports
├── 📁 Accounting/               # Revenue records, subscription audits
├── 📁 Logs/                     # All watcher and script logs
│
├── 📄 Dashboard.md              # Live status: balance, messages, projects
├── 📄 Company_Handbook.md       # Operating rules and escalation policy
├── 📄 Business_Goals.md         # Q1 KPIs and active projects
│
├── 🐍 gmail_watcher.py          # Gmail polling sentinel
├── 🐍 whatsapp_watcher.py       # WhatsApp Web monitoring
├── 🐍 linkedin_poster.py        # LinkedIn Playwright poster
├── 🐍 facebook_playwright_poster.py   # Facebook Page poster
├── 🐍 instagram_playwright_poster.py  # Instagram feed + story poster
├── 🐍 email_mcp_server.py       # FastMCP email tools
├── 🐍 email_approval_watcher.py # Polls Approved/ and sends emails
├── 🐍 odoo_mcp_server.py        # FastMCP Odoo accounting tools
├── 🐍 weekly_ceo_briefing.py    # Monday morning AI report generator
├── 🐍 ralph_loop.py             # External loop orchestrator
├── 🐍 ralph_hook.py             # Claude Code Stop hook
│
├── 📁 .claude/
│   ├── settings.json            # Stop hook configuration
│   └── skills/                  # 10 Agent Skills (SKILL.md per skill)
│       ├── SKILLS_INDEX.md
│       ├── gmail/   email/   whatsapp/
│       ├── linkedin/   facebook/   instagram/   social/
│       ├── odoo/   ceo-briefing/   ralph/
│
└── requirements*.txt            # Per-component Python dependencies
```

---

## Setup Instructions

### Prerequisites
- Python 3.13+ installed
- Claude Code CLI installed and authenticated
- Git installed

### Step 1 — Clone the vault
```bash
git clone <your-repo-url> D:\Digital_FTE_FINALE
cd D:\Digital_FTE_FINALE
```

### Step 2 — Gmail Watcher
```bash
pip install -r requirements.txt
# Place credentials.json (from Google Cloud Console → OAuth 2.0 Client) in vault root
python gmail_watcher.py   # First run: browser opens for OAuth consent
```
See `README_GMAIL_SETUP.txt` for full Google Cloud Console walkthrough.

### Step 3 — WhatsApp Watcher
```bash
pip install -r requirements_whatsapp.txt
python -m playwright install chromium
python whatsapp_watcher.py   # First run: scan QR code in visible browser
```
See `README_WHATSAPP_SETUP.txt` for full setup guide.

### Step 4 — Email MCP Server
```bash
pip install -r requirements_email_mcp.txt
# Add to %APPDATA%\Claude\claude_desktop_config.json:
# "email": { "command": "python", "args": ["D:\\Digital_FTE_FINALE\\email_mcp_server.py"] }
python email_approval_watcher.py   # Start the send-on-approval daemon
```
See `README_EMAIL_MCP.txt` for OAuth (send scope) setup.

### Step 5 — LinkedIn Poster
```bash
pip install -r requirements_linkedin.txt
python -m playwright install chromium
python linkedin_poster.py   # First run: log in manually in visible browser
```
See `README_LINKEDIN_SETUP.txt` for full guide.

### Step 6 — Facebook & Instagram Posters
```bash
# Facebook
python facebook_playwright_poster.py   # First run: log in manually

# Instagram
pip install -r requirements_instagram.txt
python instagram_playwright_poster.py  # First run: log in manually
```
See `README_SOCIAL_SETUP.txt` for both platforms.

### Step 7 — Odoo MCP Server
```bash
# Copy and fill in odoo_config.env:
# ODOO_URL / ODOO_DB / ODOO_USERNAME / ODOO_API_KEY
# Add to claude_desktop_config.json (same pattern as email MCP)
```
See `README_ODOO_MCP.txt` for API key generation in Odoo Settings.

### Step 8 — Weekly CEO Briefing
```bash
pip install -r requirements_ceo_briefing.txt
# Set ANTHROPIC_API_KEY as a System environment variable:
setx ANTHROPIC_API_KEY "your_key_here"

# Manual run:
python weekly_ceo_briefing.py

# Schedule every Sunday 9PM (run as Administrator):
powershell -ExecutionPolicy Bypass -File setup_ceo_briefing_scheduler.ps1
```

### Step 9 — Ralph Wiggum Loop (already configured)
The Stop hook is registered in `.claude/settings.json`. To run any task in a loop:
```bash
python ralph_loop.py "Process all emails in Needs_Action and categorize them"
python ralph_loop.py "Create LinkedIn posts for all topics in Business_Goals.md" --max-iterations 3
```

---

## Security

### Credentials & Secrets
| File | Type | Handling |
|------|------|----------|
| `credentials.json` | Google OAuth client | **Never committed** — in `.gitignore` |
| `token.json` / `token_send.json` | Gmail OAuth tokens | **Never committed** — in `.gitignore` |
| `odoo_config.env` | Odoo API key | **Never committed** — in `.gitignore` |
| `social_config.env` | Meta API tokens | **Never committed** — in `.gitignore` |
| `*_session/` | Playwright browser sessions | **Never committed** — in `.gitignore` |

### Human-in-the-Loop (HITL) Gates
Every external action requires human approval before execution:

| Action | Gate |
|--------|------|
| Send email | Human moves `SEND_EMAIL_*.md` from `Pending_Approval/` → `Approved/` |
| Post to LinkedIn | Human sets `status: approved` in post file |
| Post to Facebook | Human sets `status: approved` in post file |
| Post to Instagram | Human sets `status: approved` in post file |
| Create invoice | Human confirms Draft in Odoo UI before sending |
| Any payment ≥ $100 | Always escalated — never actioned autonomously |
| Legal / compliance | Always escalated — per `Company_Handbook.md` |

### Operating Rules (Company_Handbook.md)
- **Payment threshold:** Autonomous action only under $100; ≥$100 requires human approval
- **Working hours:** Active decisions 9AM–6PM Mon–Fri; monitoring is 24/7
- **Escalation:** Legal, compliance, unknown vendors, disputes → always escalate
- **File retention:** Files are never deleted — moved to `Rejected/` or `Done/`

---

## Agent Skills

This project implements the full [Anthropic Agent Skills](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview) specification. Each skill lives in `.claude/skills/<name>/SKILL.md` and includes:

- **Trigger phrases** — natural language that activates the skill
- **Input format** — exact file formats and required fields
- **Output format** — every file produced and where it lands
- **Dependencies** — scripts, packages, tokens, sessions required
- **Error handling** — specific errors mapped to exact recovery steps
- **Example prompts** — 5+ copy-paste ready prompts

| Skill | What it does |
|-------|-------------|
| `gmail` | Capture and triage Gmail → `Needs_Action/` |
| `whatsapp` | Capture WhatsApp keyword messages → `Needs_Action/` |
| `email` | MCP tools: draft, queue, and send emails with HITL |
| `linkedin` | Create and post approved LinkedIn content |
| `facebook` | Create and post approved Facebook Page content |
| `instagram` | Create and post approved Instagram feed/story content |
| `social` | Combined FB+IG workflow using shared `SOCIAL_*.md` format |
| `odoo` | MCP tools: invoices, customers, accounting summary |
| `ceo-briefing` | Read vault → Claude API → Monday morning CEO report |
| `ralph` | Loop Claude until task fully complete (Stop hook pattern) |

---

## The "Aha!" Moment

> A Digital FTE works nearly **9,000 hours a year** vs a human's 2,000.
> The cost per task drops from ~$5.00 to ~$0.50 — an **85–90% cost saving**.
> That's usually the threshold where a CEO approves a project without further debate.

---

## License

MIT — use freely, adapt freely, hire your Digital FTE today.
