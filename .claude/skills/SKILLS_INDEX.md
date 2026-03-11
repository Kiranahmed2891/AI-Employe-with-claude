# Skills Index — AI Employee Vault

All skills available in this vault. Each skill has a full SKILL.md with trigger phrases,
input/output format, dependencies, and error handling.

---

## Quick Reference

| Skill | Trigger | Script | What it does |
|-------|---------|--------|--------------|
| `gmail` | "Check emails / Monitor Gmail" | `gmail_watcher.py` | Polls Gmail, saves important emails to Needs_Action/ |
| `whatsapp` | "Check WhatsApp / Monitor messages" | `whatsapp_watcher.py` | Polls WhatsApp Web for keyword-matched messages |
| `email` | "Send/draft/queue an email" | `email_mcp_server.py` | MCP tools: draft, queue, and send emails (HITL) |
| `linkedin` | "Post to LinkedIn / Draft LinkedIn content" | `linkedin_poster.py` | Creates and posts approved LinkedIn posts |
| `facebook` | "Post to Facebook / Draft Facebook content" | `facebook_playwright_poster.py` | Creates and posts approved Facebook page posts |
| `instagram` | "Post to Instagram / IG story" | `instagram_playwright_poster.py` | Posts approved content (feed or auto-generated story) |
| `social` | "Post to social media / Cross-post" | Both poster scripts | Combined workflow for FB + IG using shared SOCIAL_*.md format |
| `odoo` | "Create invoice / List invoices / Customer lookup" | `odoo_mcp_server.py` | MCP tools for Odoo: invoices, customers, accounting |
| `ceo-briefing` | "Generate CEO briefing / Weekly report" | `weekly_ceo_briefing.py` | Reads vault, calls Claude API, generates Monday briefing |
| `ralph` | "Loop until done / Run autonomously" | `ralph_loop.py` | Loops Claude Code until a task is fully complete |

---

## Skills That Work Together

### Email Triage Cluster
```
gmail  →  (emails land in Needs_Action/)  →  email  →  (replies queued)  →  human approves
```
- `gmail` captures incoming emails
- `email` drafts and queues replies via MCP
- Human moves `SEND_EMAIL_*.md` from `Pending_Approval/` to `Approved/`
- `email_approval_watcher.py` auto-sends approved emails

### WhatsApp Triage Cluster
```
whatsapp  →  (messages land in Needs_Action/)  →  email  →  (reply drafted)  →  human sends
```
- `whatsapp` captures keyword-matched messages
- `email` can draft a reply email to the same contact
- WhatsApp replies are manual (saved to `Pending_Approval/WHATSAPP_REPLY_*.md`)

### Social Media Content Cluster
```
social (draft)  →  human approves  →  facebook / instagram / linkedin  →  Done/
```
- `social` defines the shared `SOCIAL_*.md` format used by both FB and IG
- `linkedin` uses its own `LINKEDIN_*.md` format
- All three are HITL — nothing posts without `status: approved`

### Accounting Cluster
```
odoo  →  (draft invoice created)  →  human confirms in Odoo UI  →  ceo-briefing reads Accounting/
```
- `odoo` creates draft invoices via XML-RPC
- Invoices ≥ $100 always require human confirmation (Company_Handbook.md rule)
- `ceo-briefing` reads `Accounting/Current_Month.md` for revenue summary

### Automation Amplifier
```
ralph  →  (loops any skill)  →  continues until all files processed
```
- `ralph` wraps any task that needs to run until a batch is fully complete
- Pairs with: `gmail`, `email`, `social`, `odoo`, `ceo-briefing`

---

## Complete Business Workflow

### Daily Operations Flow
```
Morning
  ├── gmail watcher (running 24/7) → Needs_Action/EMAIL_*.md
  ├── whatsapp watcher (running 24/7) → Needs_Action/WHATSAPP_*.md
  └── Claude reviews Needs_Action/ → categorizes, drafts replies

Mid-day
  ├── email skill → queues replies to Pending_Approval/
  ├── human approves emails → moves to Approved/
  └── email_approval_watcher.py → sends approved emails

Content Publishing
  ├── social skill → creates SOCIAL_*.md posts (status: pending)
  ├── linkedin skill → creates LINKEDIN_*.md posts (status: pending)
  ├── human approves → changes status: approved
  └── Run facebook_playwright_poster.py + instagram_playwright_poster.py + linkedin_poster.py

Accounting
  ├── odoo skill → create_invoice() for new clients/services
  └── human confirms in Odoo UI → invoice sent

End of Week (Sunday 9PM)
  └── ceo-briefing → reads all Done/, Logs/, Accounting/ → generates Monday briefing
```

### Full Pipeline: Inbound Message to Invoice

```
1. MESSAGE RECEIVED
   Gmail → Needs_Action/EMAIL_{id}.md
   WhatsApp → Needs_Action/WHATSAPP_{contact}_{ts}.md

2. TRIAGE
   Claude reads all Needs_Action/ files
   Categorizes: urgent / reply-needed / FYI / spam

3. REPLY
   email skill: draft_email() → Needs_Action/EMAIL_DRAFT_{ts}.md
   email skill: send_email() → Pending_Approval/SEND_EMAIL_{ts}.md
   Human approves → Approved/
   email_approval_watcher.py → sends → Done/

4. INVOICE (if service/payment discussed)
   odoo skill: get_customer() or create_customer()
   odoo skill: create_invoice() → Draft in Odoo
   Human confirms in Odoo UI → Invoice sent

5. SOCIAL MEDIA FOLLOW-UP (if milestone/announcement)
   social skill → Needs_Action/SOCIAL_{name}.md (status: pending)
   Human approves → status: approved
   Run poster scripts → Done/SOCIAL_posted_*

6. WEEKLY BRIEFING
   ceo-briefing → reads Done/ + Logs/ + Accounting/
   → Briefings/YYYY-MM-DD_Monday_Briefing.md
   → Dashboard.md updated
```

---

## Human-in-the-Loop (HITL) Gates

Every action that affects the outside world has a mandatory human approval step:

| Action | Gate | Location |
|--------|------|----------|
| Send email | Human moves to `Approved/` | `Pending_Approval/SEND_EMAIL_*.md` |
| Post to LinkedIn | Human sets `status: approved` | `Needs_Action/LINKEDIN_*.md` |
| Post to Facebook | Human sets `status: approved` | `Needs_Action/SOCIAL_*.md` |
| Post to Instagram | Human sets `status: approved` | `Needs_Action/SOCIAL_*.md` |
| Send invoice | Human confirms in Odoo UI | Odoo draft invoice |
| Payments ≥ $100 | Always escalate to human | Per Company_Handbook.md |
| Legal/compliance | Always escalate | Per Company_Handbook.md |

---

## Skill File Locations

```
D:\Digital_FTE_FINALE\.claude\skills\
├── SKILLS_INDEX.md          ← this file
├── ceo-briefing\SKILL.md
├── email\SKILL.md
├── facebook\SKILL.md
├── gmail\SKILL.md
├── instagram\SKILL.md
├── linkedin\SKILL.md
├── odoo\SKILL.md
├── ralph\SKILL.md
├── social\SKILL.md
└── whatsapp\SKILL.md
```

---

## Common Multi-Skill Prompts

```
"Process all incoming messages" →  gmail + whatsapp + email
"This week's content calendar" →  social + linkedin + facebook + instagram
"End of month accounting"      →  odoo + ceo-briefing
"Full weekly wrap-up"          →  ceo-briefing (reads all skills' outputs)
"Batch process everything"     →  ralph (loops any of the above)
```
