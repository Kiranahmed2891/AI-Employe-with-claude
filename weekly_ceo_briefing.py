"""
weekly_ceo_briefing.py
Generates a Monday Morning CEO Briefing from vault data using Claude AI.

Runs every Sunday at 9PM via Windows Task Scheduler.
Output: Briefings/YYYY-MM-DD_Monday_Briefing.md

Requirements:
    pip install anthropic
    set ANTHROPIC_API_KEY=your-key-here
"""

import logging
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import anthropic

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR      = Path(__file__).parent.resolve()
BRIEFINGS_DIR = BASE_DIR / "Briefings"
DONE_DIR      = BASE_DIR / "Done"
LOGS_DIR      = BASE_DIR / "Logs"
ACCOUNTING    = BASE_DIR / "Accounting"

BUSINESS_GOALS_FILE = BASE_DIR / "Business_Goals.md"
DASHBOARD_FILE      = BASE_DIR / "Dashboard.md"
ACCOUNTING_FILE     = ACCOUNTING / "Current_Month.md"

MODEL      = "claude-sonnet-4-6"
MAX_TOKENS = 2048

BRIEFINGS_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

_today    = datetime.now().strftime("%Y-%m-%d")
_log_file = LOGS_DIR / f"ceo_briefing_{_today}.log"
LOGS_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(_log_file, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Data collection helpers
# ---------------------------------------------------------------------------

def _read_safe(path: Path, max_chars: int = 6000) -> str:
    """Read a file safely, truncating if too long."""
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
        if len(text) > max_chars:
            text = text[:max_chars] + "\n...[truncated]"
        return text
    except Exception:
        return ""


def read_business_goals() -> str:
    if BUSINESS_GOALS_FILE.exists():
        log.info("Reading Business_Goals.md")
        return _read_safe(BUSINESS_GOALS_FILE)
    return "Business_Goals.md not found."


def read_done_files(days: int = 7) -> dict:
    """
    Scan Done/ for files modified in the past N days.
    Returns counts by category and content samples.
    """
    cutoff = datetime.now() - timedelta(days=days)
    result = {
        "total": 0,
        "emails": 0,
        "facebook": 0,
        "instagram": 0,
        "linkedin": 0,
        "other": 0,
        "file_names": [],
        "content_samples": [],
    }

    if not DONE_DIR.exists():
        return result

    for path in sorted(DONE_DIR.iterdir()):
        if not path.is_file():
            continue
        try:
            if datetime.fromtimestamp(path.stat().st_mtime) < cutoff:
                continue
        except Exception:
            continue

        name = path.name.lower()
        result["total"] += 1
        result["file_names"].append(path.name)

        if "email" in name or "send_email" in name:
            result["emails"] += 1
        elif "posted_fb" in name or "facebook" in name:
            result["facebook"] += 1
        elif "posted_ig" in name or "instagram" in name:
            result["instagram"] += 1
        elif "linkedin" in name:
            result["linkedin"] += 1
        else:
            result["other"] += 1

        # Grab content samples from first 5 files
        if len(result["content_samples"]) < 5:
            sample = _read_safe(path, max_chars=400)
            if sample:
                result["content_samples"].append(f"**{path.name}**\n{sample}")

    log.info(
        f"Done/ (past {days}d): {result['total']} files — "
        f"email:{result['emails']} fb:{result['facebook']} "
        f"ig:{result['instagram']} li:{result['linkedin']} other:{result['other']}"
    )
    return result


def read_logs_summary(days: int = 7) -> str:
    """Scan recent log files for activity counts and errors."""
    if not LOGS_DIR.exists():
        return "Logs/ folder not found."

    cutoff   = datetime.now() - timedelta(days=days)
    lines_out = []
    all_errors = []

    for path in sorted(LOGS_DIR.glob("*.log")):
        try:
            if datetime.fromtimestamp(path.stat().st_mtime) < cutoff:
                continue
        except Exception:
            continue
        try:
            text  = path.read_text(encoding="utf-8", errors="ignore")
            lines = text.splitlines()
            errs  = [l for l in lines if "[ERROR]" in l or "[WARNING]" in l]
            all_errors.extend(errs[:5])
            lines_out.append(
                f"- {path.name}: {len(lines)} log lines, {len(errs)} errors/warnings"
            )
        except Exception:
            continue

    summary = "\n".join(lines_out) if lines_out else "No recent log files."
    if all_errors:
        summary += "\n\nSample errors/warnings:\n" + "\n".join(all_errors[:15])
    return summary


def read_accounting() -> str:
    """Read Accounting/Current_Month.md, or any .md in Accounting/."""
    if ACCOUNTING_FILE.exists():
        log.info("Reading Accounting/Current_Month.md")
        return _read_safe(ACCOUNTING_FILE)
    if ACCOUNTING.exists():
        for path in sorted(ACCOUNTING.glob("*.md"), reverse=True)[:1]:
            log.info(f"Reading {path.name}")
            return _read_safe(path)
    return "No accounting data found."


def read_dashboard() -> str:
    if DASHBOARD_FILE.exists():
        return _read_safe(DASHBOARD_FILE, max_chars=2000)
    return "Dashboard.md not found."

# ---------------------------------------------------------------------------
# Prompt builder
# ---------------------------------------------------------------------------

def build_prompt(
    goals: str,
    done: dict,
    logs: str,
    accounting: str,
    dashboard: str,
    week_start: str,
    week_end: str,
    monday_str: str,
) -> str:
    samples = (
        "\n\n".join(done["content_samples"])
        if done["content_samples"]
        else "No content samples available."
    )
    file_list = (
        "\n".join(f"  - {n}" for n in done["file_names"][:30])
        if done["file_names"]
        else "  (none)"
    )

    return f"""You are the AI Chief of Staff for AI Employee Services.
Generate a concise, insightful Monday Morning CEO Briefing for the week of {week_start} to {week_end}.

---
## DATA PROVIDED

### Business Goals
{goals}

### Current Dashboard
{dashboard}

### Work Completed This Week (Done/ folder)
Total items completed: {done['total']}
  - Emails sent/processed : {done['emails']}
  - Facebook posts        : {done['facebook']}
  - Instagram posts       : {done['instagram']}
  - LinkedIn posts        : {done['linkedin']}
  - Other tasks           : {done['other']}

Completed file names:
{file_list}

Content samples from completed work:
{samples}

### System Activity (Logs)
{logs}

### Accounting / Revenue
{accounting}

---
## OUTPUT FORMAT

Generate the briefing in this exact markdown structure:

# Monday Morning CEO Briefing
**Date:** {monday_str}
**Week Covered:** {week_start} → {week_end}

## Executive Summary
[2–3 sentences summarising the week at a high level]

## Weekly Performance

### Revenue & Accounting
[What happened financially this week based on accounting data]

### Tasks Completed
[Summary with counts — total, by category]

### Communications Processed
[Emails, WhatsApp, client messages handled]

### Social Media Activity
[Facebook, Instagram, LinkedIn posts — what was posted]

## Bottlenecks & Issues
[Any errors in logs, tasks not completed, things that need attention]

## 3 Proactive Suggestions
1. [Specific, actionable — based on the data above]
2. [Specific, actionable — based on the data above]
3. [Specific, actionable — based on the data above]

## Next Week Priorities
[Top 3 priorities derived from Business Goals and current state]

---
*Generated by AI Employee Vault — {datetime.now().strftime("%Y-%m-%d %H:%M")}*
"""

# ---------------------------------------------------------------------------
# Claude API call
# ---------------------------------------------------------------------------

def generate_briefing(prompt: str) -> str:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY environment variable is not set.\n"
            "Run:  set ANTHROPIC_API_KEY=sk-ant-...\n"
            "Or add it to your Windows System Environment Variables."
        )

    log.info(f"Calling Claude API  model={MODEL}  max_tokens={MAX_TOKENS}")
    client  = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        messages=[{"role": "user", "content": prompt}],
    )
    log.info(
        f"API response received — "
        f"input_tokens={message.usage.input_tokens}  "
        f"output_tokens={message.usage.output_tokens}"
    )
    return message.content[0].text

# ---------------------------------------------------------------------------
# Save & update
# ---------------------------------------------------------------------------

def save_briefing(content: str, monday_str: str) -> Path:
    filename = f"{monday_str}_Monday_Briefing.md"
    dest     = BRIEFINGS_DIR / filename
    dest.write_text(content, encoding="utf-8")
    log.info(f"Briefing saved → Briefings/{filename}")
    return dest


def update_dashboard(briefing: str, monday_str: str, briefing_path: Path) -> None:
    """Insert a summary block at the top of Dashboard.md."""
    if not DASHBOARD_FILE.exists():
        log.info("Dashboard.md not found — skipping update.")
        return

    existing = DASHBOARD_FILE.read_text(encoding="utf-8")

    # Pull first 10 non-empty, non-heading lines as snippet
    snippet_lines = []
    for line in briefing.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("*Generated"):
            continue
        snippet_lines.append(stripped)
        if len(snippet_lines) >= 8:
            break
    snippet = "\n".join(snippet_lines)

    entry = (
        f"\n\n## Latest CEO Briefing — {monday_str}\n"
        f"> **File:** `Briefings/{briefing_path.name}`\n\n"
        f"{snippet}\n\n"
        f"---"
    )

    # Insert immediately after the first heading line
    if "\n" in existing:
        first_newline = existing.index("\n")
        updated = existing[: first_newline + 1] + entry + existing[first_newline + 1 :]
    else:
        updated = existing + entry

    DASHBOARD_FILE.write_text(updated, encoding="utf-8")
    log.info("Dashboard.md updated.")

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    now        = datetime.now()
    monday     = now + timedelta(days=1)            # script runs Sunday → Monday
    monday_str = monday.strftime("%Y-%m-%d")
    week_start = (now - timedelta(days=6)).strftime("%Y-%m-%d")
    week_end   = now.strftime("%Y-%m-%d")

    log.info("=" * 60)
    log.info("Weekly CEO Briefing Generator")
    log.info(f"Week   : {week_start} → {week_end}")
    log.info(f"Monday : {monday_str}")
    log.info("=" * 60)

    # --- Collect ---
    log.info("Collecting vault data…")
    goals      = read_business_goals()
    done       = read_done_files(days=7)
    logs       = read_logs_summary(days=7)
    accounting = read_accounting()
    dashboard  = read_dashboard()

    # --- Build prompt ---
    prompt = build_prompt(
        goals=goals,
        done=done,
        logs=logs,
        accounting=accounting,
        dashboard=dashboard,
        week_start=week_start,
        week_end=week_end,
        monday_str=monday_str,
    )

    # --- Generate ---
    try:
        briefing = generate_briefing(prompt)
    except RuntimeError as e:
        log.error(str(e))
        sys.exit(1)
    except Exception as e:
        log.error(f"Claude API error: {e}")
        sys.exit(1)

    # --- Save ---
    briefing_path = save_briefing(briefing, monday_str)
    update_dashboard(briefing, monday_str, briefing_path)

    log.info("CEO Briefing complete.")
    print()
    print("=" * 60)
    print(f"  Briefing saved: {briefing_path}")
    print("=" * 60)
    print()
    print(briefing[:1000])   # preview first 1000 chars in terminal
    if len(briefing) > 1000:
        print(f"\n... ({len(briefing) - 1000} more characters) — see full file above.")


if __name__ == "__main__":
    main()
