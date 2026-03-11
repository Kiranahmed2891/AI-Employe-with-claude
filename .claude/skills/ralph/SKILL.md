# Skill: Ralph Wiggum Loop

## What This Skill Does
Runs Claude Code in a loop until a task is fully complete. Two components: an external loop orchestrator (`ralph_loop.py`) and a Claude Code Stop hook (`ralph_hook.py`) that prevents Claude from stopping mid-task.

## Scripts
- `D:\Digital_FTE_FINALE\ralph_loop.py` — External loop runner
- `D:\Digital_FTE_FINALE\ralph_hook.py` — Claude Code Stop hook

---

## Trigger Phrases
Use this skill when the user says things like:
- "Run this task in a loop until done" / "Keep going until complete"
- "Use Ralph to process all [X]" / "Loop through all emails/messages/posts"
- "Don't stop until you've finished [task]"
- "Run ralph_loop for [task]" / "Use the loop to [task]"
- "Batch process [folder]" / "Keep working until everything is handled"
- "Run autonomously until [condition]"

---

## Input Format

### Command line:
```bash
python D:\Digital_FTE_FINALE\ralph_loop.py "task description here"
python D:\Digital_FTE_FINALE\ralph_loop.py "task description" --max-iterations 5
```

### Task description rules:
- Be specific about what "done" means (e.g., "process ALL emails", "create invoices for EVERY client")
- Include the target folder or files
- Claude must follow the completion protocol (edit state file + move to Done/)

### State file (auto-created by ralph_loop.py):
```yaml
# Plans/RALPH_TASK_{timestamp}.md
---
task: Process all emails in Needs_Action
status: in_progress
iterations: 2
max_iterations: 10
created: 2026-03-03T10:00:00
last_updated: 2026-03-03T10:05:00
---
```

---

## Output Format
| Output | Location | Description |
|--------|----------|-------------|
| Task state (active) | `Plans/RALPH_TASK_{ts}.md` | Tracks iteration count and status |
| Task state (done) | `Done/RALPH_TASK_{ts}.md` | Moved here when complete |
| Task output files | Varies by task | Emails drafted, posts created, invoices made, etc. |
| Loop log | `Logs/ralph_loop_YYYY-MM-DD.log` | Iteration history |
| Hook log | `Logs/ralph_hook_YYYY-MM-DD.log` | Stop-hook decisions |

**Completion protocol — Claude MUST do both:**
1. Edit `Plans/RALPH_TASK_{ts}.md` → change `status: in_progress` → `status: complete`
2. Move file: `Plans/RALPH_TASK_{ts}.md` → `Done/RALPH_TASK_{ts}.md`

---

## Dependencies
| Dependency | Purpose |
|------------|---------|
| `claude` CLI | Must be installed and on PATH |
| `.claude/settings.json` | Stop hook must be registered (already configured) |
| `ralph_hook.py` | Blocks premature stop; reads Plans/ state file |
| `--dangerously-skip-permissions` | Required for non-interactive Claude subprocess |
| Any skill being looped | e.g., `gmail`, `email`, `social`, `odoo` |

---

## Error Handling
| Error | Action |
|-------|--------|
| Task never completes (loops forever) | Set `--max-iterations N`; state file gets `status: FAILED` at limit |
| Stop hook path mangled on Windows | Use forward slashes in settings.json: `"python D:/Digital_FTE_FINALE/ralph_hook.py"` |
| Nested session error (`CLAUDECODE` env conflict) | `ralph_loop.py` unsets `CLAUDECODE` before launching subprocess — already handled |
| Claude exits without completing | Hook should re-trigger; if not, check `Logs/ralph_hook_*.log` |
| Task partially done across iterations | Each iteration picks up where it left off if files are tracked properly |
| `status: FAILED` in Plans file | Investigate `Logs/ralph_loop_*.log`; re-run with more iterations or simpler task |
| Stop hook fires but task is actually done | Verify Claude wrote `status: complete` AND moved file to Done/ |

---

## How to Use

### Run a task in a loop
```
python D:\Digital_FTE_FINALE\ralph_loop.py "task description here"
```

### With custom iteration limit
```
python D:\Digital_FTE_FINALE\ralph_loop.py "task description" --max-iterations 5
```

---

## How It Works

1. Creates `Plans/RALPH_TASK_{timestamp}.md` with task + completion instructions
2. Runs `claude --print "task + state file instructions" --dangerously-skip-permissions`
3. After Claude exits, checks if task is done:
   - **Primary**: `Done/RALPH_TASK_{timestamp}.md` exists (file moved there)
   - **Secondary**: `status: complete` inside the Plans file
4. If not done → increments iteration → runs Claude again
5. Stops when done or max iterations reached (marks `status: FAILED`)

---

## Stop Hook Setup
The hook is registered in `.claude/settings.json` (already configured):
```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python D:/Digital_FTE_FINALE/ralph_hook.py"
          }
        ]
      }
    ]
  }
}
```
The hook fires on every Claude session stop. If a Ralph task is in progress, it blocks the stop and tells Claude to keep working.

---

## Example Prompts

```
python D:\Digital_FTE_FINALE\ralph_loop.py "Process all emails in Needs_Action/:
categorize each as urgent/reply-needed/FYI, draft replies for reply-needed,
move FYI to Done/. Do not stop until ALL EMAIL_*.md files are handled."
```

```
python D:\Digital_FTE_FINALE\ralph_loop.py "Read all WHATSAPP_*.md files in Needs_Action/
and draft replies for any payment-related messages. Save drafts to Pending_Approval/."
```

```
python D:\Digital_FTE_FINALE\ralph_loop.py "Generate the CEO briefing, save to Briefings/,
then update Dashboard.md with the summary." --max-iterations 3
```

```
python D:\Digital_FTE_FINALE\ralph_loop.py "Create LinkedIn posts for all 5 topics
in Business_Goals.md. Save each to Needs_Action/ with status: pending." --max-iterations 3
```

```
python D:\Digital_FTE_FINALE\ralph_loop.py "Audit Accounting/Current_Month.md and
create Odoo draft invoices for any clients without an existing invoice." --max-iterations 5
```

```
python D:\Digital_FTE_FINALE\ralph_loop.py "Post all approved SOCIAL_*.md content
to Facebook and Instagram using the poster scripts."
```

---

## File Locations
| File | Description |
|------|-------------|
| `Plans/RALPH_TASK_{ts}.md` | Active task state (in progress) |
| `Done/RALPH_TASK_{ts}.md` | Completed task (moved here when done) |
| `Logs/ralph_loop_YYYY-MM-DD.log` | Loop orchestrator log |
| `Logs/ralph_hook_YYYY-MM-DD.log` | Stop hook decision log |

## Iteration Limits
- Default: 10 iterations
- Per task: `--max-iterations N`
- On failure: `status: FAILED` written to Plans file

## Notes
- `CLAUDECODE` env var is unset before subprocess launch (prevents nested session error)
- `--print` flag makes claude non-interactive (exits when done, no hanging)
- Stop hook has safety valve: if `stop_hook_active=True`, always allows stop (no infinite loop)
- See `README_RALPH_LOOP.txt` for full documentation
