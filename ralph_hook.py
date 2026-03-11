"""
ralph_hook.py — Claude Code Stop Hook for Ralph Wiggum Loop

Registered as a Stop hook in .claude/settings.json.
When Claude Code is about to stop, this hook checks whether the active
Ralph loop task is complete. If not, it blocks the stop and tells Claude
to keep working.

Hook protocol:
    Input  (stdin) : JSON event from Claude Code
    Output (stdout): JSON decision — {"decision": "block", "reason": "..."}
                                  or {"decision": "approve"}
    Exit code      : 0 (always — decision is communicated via JSON)

Register in  %USERPROFILE%\.claude\settings.json :
    {
      "hooks": {
        "Stop": [
          {
            "hooks": [
              {
                "type": "command",
                "command": "python D:\\\\Digital_FTE_FINALE\\\\ralph_hook.py"
              }
            ]
          }
        ]
      }
    }
"""

import json
import sys
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

BASE_DIR  = Path(__file__).parent.resolve()
PLANS_DIR = BASE_DIR / "Plans"
DONE_DIR  = BASE_DIR / "Done"
LOGS_DIR  = BASE_DIR / "Logs"
LOGS_DIR.mkdir(exist_ok=True)

_log_file = LOGS_DIR / f"ralph_hook_{datetime.now().strftime('%Y-%m-%d')}.log"


def _log(msg: str) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with _log_file.open("a", encoding="utf-8") as f:
            f.write(f"{ts} {msg}\n")
    except Exception:
        pass

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def find_active_task() -> Path | None:
    """Return the most recently modified RALPH_TASK_*.md in Plans/, or None."""
    if not PLANS_DIR.exists():
        return None
    tasks = sorted(
        PLANS_DIR.glob("RALPH_TASK_*.md"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return tasks[0] if tasks else None


def read_state(path: Path) -> dict:
    """Parse frontmatter fields from a state file."""
    state = {
        "task": "(unknown)",
        "status": "in_progress",
        "iterations": 0,
        "max_iterations": 10,
    }
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            for key in ("task", "status", "iterations", "max_iterations"):
                if line.startswith(f"{key}:"):
                    state[key] = line.split(":", 1)[1].strip()
    except Exception:
        pass
    try:
        state["iterations"]     = int(state["iterations"])
        state["max_iterations"] = int(state["max_iterations"])
    except Exception:
        pass
    return state


def approve() -> None:
    """Output approval decision and exit."""
    print(json.dumps({"decision": "approve"}))
    sys.exit(0)


def block(reason: str) -> None:
    """Output block decision with reason and exit."""
    print(json.dumps({"decision": "block", "reason": reason}))
    sys.exit(0)

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    # Read hook event from Claude Code
    try:
        raw        = sys.stdin.read()
        hook_input = json.loads(raw) if raw.strip() else {}
    except Exception:
        hook_input = {}

    _log(f"Stop hook fired. stop_hook_active={hook_input.get('stop_hook_active')}")

    # Safety valve — if a stop hook has already fired this turn, allow stop.
    # This prevents an infinite loop within a single Claude session.
    if hook_input.get("stop_hook_active", False):
        _log("stop_hook_active=True — allowing stop to prevent infinite loop.")
        approve()

    # Find the active Ralph task
    task_path = find_active_task()
    if task_path is None:
        _log("No active RALPH_TASK found — allowing stop.")
        approve()

    # Check primary completion signal: file moved to Done/
    done_path = DONE_DIR / task_path.name
    if done_path.exists():
        _log(f"Task complete — {task_path.name} found in Done/.")
        approve()

    # Check secondary signal: status changed inside the file
    state = read_state(task_path)
    if state["status"] in ("complete", "done"):
        _log(f"Task status={state['status']} — allowing stop.")
        approve()

    # Check for explicit failure or max iterations
    if state["status"] == "FAILED":
        _log("Task marked FAILED — allowing stop.")
        approve()

    if state["iterations"] >= state["max_iterations"]:
        _log(f"Max iterations reached ({state['max_iterations']}) — allowing stop.")
        # Mark as failed
        try:
            content = task_path.read_text(encoding="utf-8")
            content = content.replace("status: in_progress", "status: FAILED")
            task_path.write_text(content, encoding="utf-8")
        except Exception:
            pass
        approve()

    # Task is still in progress — block the stop and tell Claude to continue
    reason = (
        f"Ralph Loop: task not yet complete.\n\n"
        f"Task: {state['task']}\n"
        f"Iterations so far: {state['iterations']} / {state['max_iterations']}\n"
        f"State file: Plans/{task_path.name}\n\n"
        f"Continue working on the task. When fully complete:\n"
        f"  1. Update Plans/{task_path.name} — set status: complete\n"
        f"  2. Move the file to Done/{task_path.name}\n"
    )
    _log(f"Blocking stop — task in progress. iter={state['iterations']}/{state['max_iterations']}")
    block(reason)


if __name__ == "__main__":
    main()
