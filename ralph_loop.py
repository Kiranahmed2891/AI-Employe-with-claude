"""
ralph_loop.py — Ralph Wiggum Loop Orchestrator

Runs Claude Code in a loop until the task is marked complete.
Completion is signalled by the state file moving from Plans/ to Done/.

Usage:
    python ralph_loop.py "Process all emails in Needs_Action and categorize them"
    python ralph_loop.py "Post to Facebook" --max-iterations 5

How it works:
    1. Creates Plans/RALPH_TASK_{timestamp}.md with task details
    2. Runs: claude -p "<task + instructions to move state file when done>"
    3. After Claude exits, checks if state file is in Done/
    4. If not done → increments iterations → runs Claude again
    5. Stops when done, or when max_iterations is reached
"""

import argparse
import logging
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR   = Path(__file__).parent.resolve()
PLANS_DIR  = BASE_DIR / "Plans"
DONE_DIR   = BASE_DIR / "Done"
LOGS_DIR   = BASE_DIR / "Logs"

for _d in [PLANS_DIR, DONE_DIR, LOGS_DIR]:
    _d.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

_today    = datetime.now().strftime("%Y-%m-%d")
_log_file = LOGS_DIR / f"ralph_loop_{_today}.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(_log_file, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("ralph")

# ---------------------------------------------------------------------------
# State file helpers
# ---------------------------------------------------------------------------

def create_state_file(task: str, max_iter: int) -> Path:
    ts    = datetime.now().strftime("%Y%m%d_%H%M%S")
    fname = f"RALPH_TASK_{ts}.md"
    path  = PLANS_DIR / fname
    path.write_text(
        f"---\n"
        f"task: {task}\n"
        f"status: in_progress\n"
        f"iterations: 0\n"
        f"max_iterations: {max_iter}\n"
        f"created: {datetime.now().isoformat()}\n"
        f"last_updated: {datetime.now().isoformat()}\n"
        f"---\n\n"
        f"# Ralph Loop Task\n\n"
        f"**Task:** {task}\n\n"
        f"**Status:** in_progress  \n"
        f"**Iterations:** 0 / {max_iter}\n\n"
        f"## Instructions for Claude\n\n"
        f"Work on the task above. When it is **fully complete**:\n"
        f"1. Update this file: change `status: in_progress` → `status: complete`\n"
        f"2. Move this file from `Plans/{fname}` to `Done/{fname}`\n\n"
        f"Do NOT move the file until all work is verified complete.\n\n"
        f"## Progress Log\n\n"
        f"- {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} — Task created\n",
        encoding="utf-8",
    )
    log.info(f"State file created: Plans/{fname}")
    return path


def update_state_file(path: Path, iteration: int, max_iter: int, note: str = "") -> None:
    if not path.exists():
        return
    try:
        content = path.read_text(encoding="utf-8")
        content = re.sub(r"iterations: \d+", f"iterations: {iteration}", content)
        content = re.sub(
            r"last_updated: .*",
            f"last_updated: {datetime.now().isoformat()}",
            content,
        )
        ts_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry  = f"- {ts_str} — Iteration {iteration}/{max_iter}"
        if note:
            entry += f" — {note}"
        content += f"{entry}\n"
        path.write_text(content, encoding="utf-8")
    except Exception as e:
        log.warning(f"Could not update state file: {e}")


def mark_failed(path: Path) -> None:
    if not path.exists():
        return
    try:
        content = path.read_text(encoding="utf-8")
        content = content.replace("status: in_progress", "status: FAILED")
        ts_str  = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        content += f"- {ts_str} — FAILED: max iterations reached\n"
        path.write_text(content, encoding="utf-8")
        log.error(f"State file marked FAILED: {path.name}")
    except Exception as e:
        log.warning(f"Could not mark as failed: {e}")


def is_task_done(state_path: Path) -> bool:
    # Primary signal: file moved to Done/
    if (DONE_DIR / state_path.name).exists():
        return True
    # Secondary: status changed to complete inside Plans/
    if state_path.exists():
        content = state_path.read_text(encoding="utf-8")
        if "status: complete" in content or "status: done" in content:
            return True
    return False

# ---------------------------------------------------------------------------
# Claude runner
# ---------------------------------------------------------------------------

_CLAUDE_FALLBACK_PATHS = [
    r"C:\Users\USER\AppData\Roaming\npm\claude.cmd",
    r"C:\Users\USER\AppData\Local\npm\claude.cmd",
]


def find_claude() -> str | None:
    """Locate the claude executable; return full path or None."""
    found = shutil.which("claude")
    if found:
        return found
    for p in _CLAUDE_FALLBACK_PATHS:
        if Path(p).exists():
            return p
    return None


def run_claude(task: str, state_path: Path, iteration: int, max_iter: int) -> int:
    """Invoke the claude CLI with the task + completion instructions."""
    prompt = (
        f"{task}\n\n"
        f"---\n"
        f"RALPH LOOP — Iteration {iteration}/{max_iter}\n"
        f"State file: Plans/{state_path.name}\n\n"
        f"When this task is FULLY COMPLETE:\n"
        f"  1. Edit Plans/{state_path.name} — change status to: complete\n"
        f"  2. Move Plans/{state_path.name} → Done/{state_path.name}\n\n"
        f"Do not signal completion until all work is verified done.\n"
    )

    claude_exe = find_claude()
    log.info(f"Launching claude (iteration {iteration}/{max_iter})…")

    # Remove CLAUDECODE env var so nested session check doesn't block launch
    env = os.environ.copy()
    env.pop("CLAUDECODE", None)

    if claude_exe:
        log.info(f"Claude executable: {claude_exe}")
        try:
            result = subprocess.run(
                [claude_exe, "--print", prompt, "--dangerously-skip-permissions"],
                cwd=str(BASE_DIR),
                env=env,
                timeout=300,
                capture_output=True,
                text=True,
            )
            if result.stdout:
                print(result.stdout)
            if result.stderr:
                print(result.stderr)
            return result.returncode
        except subprocess.TimeoutExpired:
            log.error("Claude timed out after 5 minutes.")
            return -1
        except (FileNotFoundError, OSError) as e:
            log.warning(f"Direct call failed ({e}), retrying with shell=True…")

    # Fallback: shell=True lets Windows resolve .cmd files via PATHEXT
    log.info("Trying: shell=True fallback…")
    try:
        exe = claude_exe or "claude"
        result = subprocess.run(
            f'"{exe}" --print "{prompt.replace(chr(34), chr(39))}" --dangerously-skip-permissions',
            cwd=str(BASE_DIR),
            shell=True,
            env=env,
            timeout=300,
            capture_output=True,
            text=True,
        )
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(result.stderr)
        return result.returncode
    except subprocess.TimeoutExpired:
        log.error("Claude timed out after 5 minutes.")
        return -1
    except Exception as e:
        log.error(
            f"'claude' could not be launched: {e}\n"
            "Install Claude Code: https://claude.ai/claude-code\n"
            "Or ensure it is on your PATH."
        )
        return -1

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ralph Wiggum Loop — run Claude Code until task is complete"
    )
    parser.add_argument("task", help="Task description for Claude to execute")
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=10,
        metavar="N",
        help="Maximum Claude runs before marking FAILED (default: 10)",
    )
    args = parser.parse_args()

    task     = args.task
    max_iter = args.max_iterations

    log.info("=" * 60)
    log.info("RALPH WIGGUM LOOP STARTING")
    log.info(f"Task           : {task}")
    log.info(f"Max iterations : {max_iter}")
    log.info(f"Log            : {_log_file}")
    log.info("=" * 60)

    state_path = create_state_file(task, max_iter)

    for iteration in range(1, max_iter + 1):
        log.info(f"--- Iteration {iteration}/{max_iter} ---")
        update_state_file(state_path, iteration, max_iter, "starting Claude run")

        exit_code = run_claude(task, state_path, iteration, max_iter)
        log.info(f"Claude exited with code: {exit_code}")

        if exit_code == -1:
            log.error("Aborting — claude CLI not available.")
            sys.exit(1)

        if is_task_done(state_path):
            log.info("Task complete — state file found in Done/.")
            log.info("Ralph loop finished successfully.")
            print(f"\nDone! See Done/{state_path.name}")
            return

        if iteration < max_iter:
            log.info("Task not yet complete. Waiting 3s before next iteration…")
            time.sleep(3)

    # Max iterations hit
    mark_failed(state_path)
    log.error(f"FAILED — task not completed after {max_iter} iterations.")
    log.error(f"State file: Plans/{state_path.name}")
    sys.exit(1)


if __name__ == "__main__":
    main()
