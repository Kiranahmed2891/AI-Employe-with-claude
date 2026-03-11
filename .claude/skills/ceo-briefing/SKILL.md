# Skill: Weekly CEO Briefing

## What This Skill Does
Generates a Monday Morning CEO Briefing by reading all vault activity from the past 7 days and calling the Claude API. Runs automatically every Sunday at 9PM via Windows Task Scheduler.

## Script
`D:\Digital_FTE_FINALE\weekly_ceo_briefing.py`

---

## Trigger Phrases
Use this skill when the user says things like:
- "Generate the CEO briefing" / "Create this week's briefing"
- "What happened this week?" / "Weekly summary"
- "Monday morning briefing" / "Run the CEO briefing"
- "How are we doing against our KPIs?" / "Weekly performance report"
- "Compare briefings" / "Show me trends from the last few weeks"
- "Read the latest briefing" / "What's in the CEO report?"

---

## Input Format
The briefing script reads these files automatically — no manual input needed:

| Source | Content read |
|--------|-------------|
| `Business_Goals.md` | Q1 targets and KPIs |
| `Dashboard.md` | Current status snapshot |
| `Done/*.md` (past 7 days) | Completed tasks, emails, posts |
| `Logs/*.log` (past 7 days) | System activity and errors |
| `Accounting/Current_Month.md` | Revenue data (optional — enriches financial section) |

**To add revenue data before running:**
```markdown
# Accounting/Current_Month.md
## Revenue
- Invoice #001: $500 (paid)
- Invoice #002: $250 (pending)
Total collected: $500
```

---

## Output Format
| Output | Location | Description |
|--------|----------|-------------|
| Briefing document | `Briefings/YYYY-MM-DD_Monday_Briefing.md` | Full weekly report |
| Dashboard update | `Dashboard.md` | Updated with briefing summary section |
| Log | `Logs/ceo_briefing_YYYY-MM-DD.log` | API call record and errors |

**Briefing sections:**
1. Executive Summary
2. Revenue & Accounting
3. Tasks Completed
4. Communications (emails handled)
5. Social Media Activity
6. Bottlenecks & Errors
7. 3 Proactive AI Suggestions
8. Next Week Priorities

---

## Dependencies
| Dependency | Purpose |
|------------|---------|
| `requirements_ceo_briefing.txt` | anthropic>=0.40.0 |
| `ANTHROPIC_API_KEY` | System environment variable — Claude API access |
| `Business_Goals.md` | KPI source (must exist) |
| `Dashboard.md` | Status source (must exist) |
| `Briefings/` folder | Output directory (auto-created if missing) |
| All other skills | Data they produce feeds into the briefing |

---

## Error Handling
| Error | Action |
|-------|--------|
| `ANTHROPIC_API_KEY` not set | Set via: `setx ANTHROPIC_API_KEY "your_key"` then restart terminal |
| `Briefings/` folder missing | Script auto-creates it; if not, create manually |
| `Business_Goals.md` missing | Briefing runs but skips KPI section; create file for full output |
| `Accounting/Current_Month.md` missing | Revenue section shows "no data" — this is acceptable |
| Claude API timeout | Retry once; check API status at status.anthropic.com |
| Empty `Done/` folder | Briefing notes "no completed tasks" — not an error |
| Task Scheduler job not running | Run `setup_ceo_briefing_scheduler.ps1` as Administrator again |
| Briefing content looks wrong | Check prompt in `weekly_ceo_briefing.py`; update context files first |

---

## How to Run

### Manual run (any time)
```
python D:\Digital_FTE_FINALE\weekly_ceo_briefing.py
```

### Scheduled (every Sunday 9PM)
Register once as Administrator:
```
powershell -ExecutionPolicy Bypass -File D:\Digital_FTE_FINALE\setup_ceo_briefing_scheduler.ps1
```
Task name: `AI_Employee_CEO_Briefing`

---

## Prerequisites
- `pip install -r requirements_ceo_briefing.txt`
- `ANTHROPIC_API_KEY` set as a System environment variable
- Model: `claude-sonnet-4-6`, max tokens: 2048

---

## Example Prompts

```
Generate this week's CEO briefing now:
python D:\Digital_FTE_FINALE\weekly_ceo_briefing.py
Then read the output from Briefings/ and give me the 3 most important action items.
```

```
Read the latest briefing from Briefings/ and give me a 3-bullet summary
of the most important points. What should I focus on today?
```

```
Update Accounting/Current_Month.md with this revenue data:
- Invoice #005: $800 paid by Acme Corp
- Invoice #006: $1,200 pending from TechStart
Then regenerate the CEO briefing.
```

```
Read Business_Goals.md and the latest briefing in Briefings/.
Tell me which Q1 KPIs we're on track for and which are at risk.
Give a red/yellow/green status for each.
```

```
Compare the last 3 briefings in Briefings/ and identify the top trend —
what keeps appearing week over week as a bottleneck or opportunity?
```

```
Read Dashboard.md and the latest CEO briefing. Update Dashboard.md
to reflect the current state of all active projects.
```

---

## Adding Revenue Data
Create/update `Accounting/Current_Month.md`:
```markdown
# Current Month — March 2026
## Revenue
- Invoice #001: $500 (paid)
- Invoice #002: $250 (pending)
Total collected: $500
```
More data = richer financial section in the briefing.

---

## File Locations
| File | Description |
|------|-------------|
| `Briefings/YYYY-MM-DD_Monday_Briefing.md` | Weekly output |
| `Dashboard.md` | Auto-updated with summary |
| `Accounting/Current_Month.md` | Revenue input |

## Logs
`Logs/ceo_briefing_YYYY-MM-DD.log`
