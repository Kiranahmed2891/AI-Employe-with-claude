================================================================================
 WEEKLY CEO BRIEFING — SETUP GUIDE
 weekly_ceo_briefing.py — AI Employee Vault
================================================================================

OVERVIEW
--------
Runs every Sunday at 9PM and generates a Monday Morning CEO Briefing using
Claude AI. The briefing summarises the week's activity across:
  - Revenue & accounting
  - Tasks completed (emails, social posts, other)
  - System activity (log analysis)
  - Bottlenecks and errors
  - 3 proactive AI suggestions
  - Next week priorities

Output:  Briefings/YYYY-MM-DD_Monday_Briefing.md
         Dashboard.md  (updated with latest briefing summary)
Log:     Logs/ceo_briefing_YYYY-MM-DD.log

================================================================================
PREREQUISITES
================================================================================

1. Python 3.9+

2. Anthropic Python SDK:
   pip install -r requirements_ceo_briefing.txt

3. API key — get yours at https://console.anthropic.com/
   Set the environment variable BEFORE running:

   Windows (current session):
     set ANTHROPIC_API_KEY=sk-ant-...

   Windows (permanent — recommended):
     1. Open Start → search "Environment Variables"
     2. Click "Environment Variables..." button
     3. Under System Variables, click New
        Name:  ANTHROPIC_API_KEY
        Value: sk-ant-...
     4. OK → OK → restart terminal

================================================================================
RUNNING MANUALLY
================================================================================

  python weekly_ceo_briefing.py

The script:
  1. Reads Business_Goals.md
  2. Scans Done/ for files from the past 7 days
  3. Scans Logs/ for activity and errors
  4. Reads Accounting/Current_Month.md (if present)
  5. Reads Dashboard.md for current state
  6. Calls Claude API (claude-sonnet-4-6)
  7. Saves briefing → Briefings/YYYY-MM-DD_Monday_Briefing.md
  8. Updates Dashboard.md with briefing summary

================================================================================
WINDOWS TASK SCHEDULER (Every Sunday 9PM)
================================================================================

Run ONCE as Administrator (right-click PowerShell → Run as Administrator):

  powershell -ExecutionPolicy Bypass -File D:\Digital_FTE_FINALE\setup_ceo_briefing_scheduler.ps1

This creates task: "AI_Employee_CEO_Briefing" — Every Sunday at 9:00 PM

To verify:
  Task Scheduler → Task Scheduler Library → AI_Employee_CEO_Briefing

To remove:
  Unregister-ScheduledTask -TaskName "AI_Employee_CEO_Briefing" -Confirm:$false

NOTE: ANTHROPIC_API_KEY must be set as a System environment variable
(not just in the current terminal session) for the scheduler to pick it up.

================================================================================
VAULT DATA USED
================================================================================

  Business_Goals.md              — Q1 targets and KPIs
  Dashboard.md                   — Current status snapshot
  Done/*.md  (past 7 days)       — Completed tasks, emails, social posts
  Logs/*.log (past 7 days)       — System activity, errors, warnings
  Accounting/Current_Month.md    — Revenue and financial data (optional)

Add revenue data to Accounting/Current_Month.md to get richer financial
sections in the briefing. Example format:

  # Current Month — March 2026
  ## Revenue
  - Invoice #001: $500 (paid)
  - Invoice #002: $250 (pending)
  Total collected: $500

================================================================================
FILE REFERENCE
================================================================================

  weekly_ceo_briefing.py              — Main script
  requirements_ceo_briefing.txt       — Python dependencies (anthropic)
  setup_ceo_briefing_scheduler.ps1    — Register Windows Task Scheduler job
  Briefings/                          — Output folder for all briefings
  Briefings/YYYY-MM-DD_Monday_Briefing.md — Generated briefing files

================================================================================
TROUBLESHOOTING
================================================================================

"ANTHROPIC_API_KEY environment variable is not set"
  → Set it as a System variable (see PREREQUISITES above)
  → Restart terminal after setting

"No module named 'anthropic'"
  → pip install -r requirements_ceo_briefing.txt

"Model not found" error
  → Update MODEL = "claude-sonnet-4-6" in weekly_ceo_briefing.py
  → Check https://docs.anthropic.com for current model IDs

Briefing content is thin
  → Fill in Business_Goals.md with real targets
  → Add Accounting/Current_Month.md with revenue data
  → More activity in Done/ folder = richer briefing

Task runs but nothing happens
  → Check Logs/ceo_briefing_YYYY-MM-DD.log for errors
  → Ensure ANTHROPIC_API_KEY is a System (not User) variable

================================================================================
