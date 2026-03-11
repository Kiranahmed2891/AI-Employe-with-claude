================================================================================
 RALPH WIGGUM LOOP — SETUP & USAGE GUIDE
 ralph_loop.py + ralph_hook.py — AI Employee Vault
================================================================================

OVERVIEW
--------
The Ralph Wiggum Loop runs Claude Code repeatedly until a task is fully
complete. Named after the Simpsons character who keeps trying — it keeps
Claude working until the job is done or it hits the iteration limit.

Two components work together:

  ralph_loop.py   — External orchestrator. Run this to kick off a loop.
                    Invokes "claude -p" in a subprocess, checks completion,
                    and re-runs Claude if the task isn't done yet.

  ralph_hook.py   — Claude Code Stop hook. Registered in settings.json.
                    Intercepts Claude's "stop" signal from inside a session
                    and blocks it if the task is still in progress.

You can use either component independently or together.

================================================================================
USAGE — ralph_loop.py (External Loop)
================================================================================

Basic usage:
  python ralph_loop.py "Task description here"

With custom iteration limit:
  python ralph_loop.py "Task description" --max-iterations 5

Examples:
  python ralph_loop.py "Process all emails in Needs_Action and categorize them"
  python ralph_loop.py "Post to Facebook" --max-iterations 5
  python ralph_loop.py "Audit all subscriptions in Accounting/Current_Month.md and flag unknowns"
  python ralph_loop.py "Reply to all emails in Needs_Action that need a response"
  python ralph_loop.py "Generate this week CEO briefing and save to Briefings/"

How it works:
  1. Creates Plans/RALPH_TASK_{timestamp}.md with task details and instructions
  2. Runs: claude -p "<task + completion instructions>" --dangerously-skip-permissions
  3. After Claude exits, checks if the task is done:
       - Primary:   Plans/RALPH_TASK_*.md moved to Done/
       - Secondary: status: complete inside the file
  4. If not done → increments iterations → runs Claude again
  5. Stops when done, or when max_iterations is reached (marks FAILED)

Output:
  Plans/RALPH_TASK_{timestamp}.md   — live state file (iterations, status)
  Done/RALPH_TASK_{timestamp}.md    — final state (when complete)
  Logs/ralph_loop_{date}.log        — run log

================================================================================
USAGE — ralph_hook.py (Stop Hook — runs inside Claude sessions)
================================================================================

The Stop hook intercepts Claude Code's "stop" event from inside a running
Claude session. If a Ralph task is in progress, Claude is told to keep working.

STEP 1 — Register the hook in Claude Code settings:

  Open (or create): C:\Users\USER\.claude\settings.json

  Add the Stop hook:

  {
    "hooks": {
      "Stop": [
        {
          "hooks": [
            {
              "type": "command",
              "command": "python D:\\Digital_FTE_FINALE\\ralph_hook.py"
            }
          ]
        }
      ]
    }
  }

  NOTE: Use double backslashes (\\) in the JSON path.

STEP 2 — Start a Claude session with a task file present in Plans/:

  The hook automatically detects the most recently modified RALPH_TASK_*.md
  in Plans/. As long as that file exists and status is not complete, the hook
  will block Claude from stopping.

How it works:
  - On every "stop" event, the hook reads stdin (JSON from Claude Code)
  - If stop_hook_active=True (hook already fired this turn) → allow stop
    (prevents infinite loop within a single session)
  - Finds the most recent Plans/RALPH_TASK_*.md
  - If none found → allow stop
  - If Done/{task}.md exists → allow stop (task complete)
  - If status: complete or status: done → allow stop
  - If status: FAILED → allow stop
  - If iterations >= max_iterations → mark FAILED → allow stop
  - Otherwise → block stop, tell Claude to keep working

Output:
  Logs/ralph_hook_{date}.log   — hook decisions and reasons

================================================================================
HOW CLAUDE SIGNALS COMPLETION
================================================================================

The task file (Plans/RALPH_TASK_{timestamp}.md) contains instructions for
Claude. When the task is fully complete, Claude must:

  1. Edit the file — change:
       status: in_progress
     to:
       status: complete

  2. Move the file from Plans/ to Done/:
       Plans/RALPH_TASK_{timestamp}.md  →  Done/RALPH_TASK_{timestamp}.md

Both signals are checked. The loop stops when either is detected.

Do NOT move the file until all work is verified complete.

================================================================================
COMBINING BOTH COMPONENTS
================================================================================

For maximum reliability, use ralph_loop.py AND have ralph_hook.py registered:

  - ralph_loop.py handles the outer loop (re-running claude if it exits)
  - ralph_hook.py handles the inner loop (preventing premature stop mid-session)

This means Claude will be blocked from stopping early AND restarted if it does
exit before finishing.

Example workflow:
  1. Register ralph_hook.py in settings.json (one-time setup)
  2. Run: python ralph_loop.py "Process all emails in Needs_Action"
  3. Claude starts, works on the task
  4. If Claude tries to stop early → ralph_hook.py blocks it and tells it to continue
  5. When Claude finishes → moves state file to Done/ → hook allows stop
  6. ralph_loop.py sees Done/ file → loop exits successfully

================================================================================
ITERATION LIMITS
================================================================================

Default: 10 iterations (ralph_loop.py); 10 iterations (ralph_hook.py reads from file)

Each time Claude runs (ralph_loop.py) or the Stop hook fires (ralph_hook.py),
the iteration count is tracked in the state file.

When max_iterations is reached:
  - State file is updated: status: FAILED
  - ralph_loop.py exits with code 1
  - ralph_hook.py allows the stop (won't keep blocking forever)

To increase the limit:
  python ralph_loop.py "Long task" --max-iterations 20

================================================================================
FILE REFERENCE
================================================================================

  ralph_loop.py                       — External loop orchestrator
  ralph_hook.py                       — Claude Code Stop hook
  Plans/RALPH_TASK_{timestamp}.md     — Active task state file
  Done/RALPH_TASK_{timestamp}.md      — Completed task (moved here when done)
  Logs/ralph_loop_{date}.log          — Loop run log
  Logs/ralph_hook_{date}.log          — Hook decision log

================================================================================
TROUBLESHOOTING
================================================================================

"'claude' command not found"
  → Install Claude Code: https://claude.ai/claude-code
  → Ensure 'claude' is on your PATH (restart terminal after install)

Hook not firing
  → Check settings.json path: C:\Users\USER\.claude\settings.json
  → Use double backslashes in the path: D:\\Digital_FTE_FINALE\\ralph_hook.py
  → Restart Claude Code after editing settings.json

Task loops forever
  → ralph_hook.py has a safety valve: if stop_hook_active=True, it allows stop
  → This prevents infinite loops within a single session
  → For outer loop: max_iterations in ralph_loop.py is the final safeguard

Task marked FAILED too quickly
  → Increase --max-iterations: python ralph_loop.py "task" --max-iterations 20
  → Check if the task is genuinely taking more iterations than expected

State file not found in Done/
  → Claude may not be following the completion instructions
  → Check Plans/RALPH_TASK_*.md — is status still 'in_progress'?
  → Add more specific completion criteria to the task description

================================================================================
