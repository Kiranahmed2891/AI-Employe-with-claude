# Skill: LinkedIn Poster

## What This Skill Does
Creates LinkedIn post files and posts approved ones to LinkedIn using browser automation. Full Human-in-the-Loop: only files with `status: approved` are posted.

## Script
`D:\Digital_FTE_FINALE\linkedin_poster.py`

---

## Trigger Phrases
Use this skill when the user says things like:
- "Post to LinkedIn" / "Create a LinkedIn post"
- "Write a LinkedIn post about [topic]"
- "Draft LinkedIn content for this week"
- "Schedule a LinkedIn post" / "Publish to LinkedIn"
- "What have we posted on LinkedIn?" / "LinkedIn post about [achievement]"
- "Post all approved LinkedIn content"

---

## Input Format
Post files saved to `Needs_Action/LINKEDIN_{title}.md` with this exact frontmatter format:

```yaml
---
title: Your Post Title
hashtags: "#AI #Automation #Business"
status: pending
---

Your post body goes here.

Write multiple paragraphs if needed.
LinkedIn supports up to ~3000 characters.
```

**Rules:**
- `status: pending` → skipped by poster
- `status: approved` → posted immediately when script runs
- Body = everything after closing `---`
- Hashtags are appended automatically at end of post

---

## Output Format
| Output | Location | Description |
|--------|----------|-------------|
| Post files (pending) | `Needs_Action/LINKEDIN_{title}.md` | Awaiting approval |
| Posted (archived) | `Done/LINKEDIN_posted_{timestamp}.md` | After successful post |
| Session | `linkedin_session/` | Persistent browser session |
| Screenshot | `linkedin_debug_final.png` (if error) | Debug evidence |

---

## Dependencies
| Dependency | Purpose |
|------------|---------|
| `requirements_linkedin.txt` | playwright==1.58.0 |
| `python -m playwright install chromium` | Browser binary |
| `linkedin_session/` | Persistent login session (auto-created) |
| Manual login | Required on first run (browser opens visibly) |

---

## Error Handling
| Error | Action |
|-------|--------|
| Session expired / logged out | Delete `linkedin_session/` folder, re-run, log in manually |
| Post not appearing on LinkedIn | Check screenshot; LinkedIn UI may have changed — report to user |
| No approved files found | Confirm at least one `LINKEDIN_*.md` has `status: approved` |
| playwright not installed | `pip install -r requirements_linkedin.txt && python -m playwright install chromium` |
| Post too long (>3000 chars) | Trim body before saving; LinkedIn rejects silently over limit |
| Posting fails mid-batch | Already-posted files are archived; re-run handles remaining files |
| LinkedIn UI changes | Script may need selector updates — check `Logs/` for errors |

---

## How to Post to LinkedIn

### Step 1 — Create a post file
```
Write a LinkedIn post about [topic]. Save to Needs_Action/LINKEDIN_{name}.md with status: pending.
```

### Step 2 — Human approves
Change `status: pending` → `status: approved` in the file.

### Step 3 — Run the poster
```
python D:\Digital_FTE_FINALE\linkedin_poster.py
```
- Picks up all `Needs_Action/LINKEDIN_*.md` with `status: approved`
- Opens browser (first run: visible for manual login → session saved to `linkedin_session/`)
- Posts to LinkedIn feed
- Moves file to `Done/LINKEDIN_posted_{timestamp}.md`
- 8-second delay between consecutive posts

## Prerequisites
- `pip install -r requirements_linkedin.txt`
- `python -m playwright install chromium`

---

## Post File Format

| Frontmatter field | Required | Description |
|-------------------|----------|-------------|
| `title`           | Yes      | Used for filename reference |
| `hashtags`        | Optional | Appended at end of post |
| `status`          | Yes      | `pending` = skip, `approved` = post |

Body: everything after the closing `---` is the post text.

---

## Template
Copy from: `Needs_Action/LINKEDIN_post_template.md`

---

## Example Prompts

```
Write a LinkedIn post about our new AI automation service — how it saves businesses
10 hours per week. Include 3 hashtags. Save to Needs_Action/LINKEDIN_ai_service.md
with status: pending.
```

```
Create a LinkedIn post celebrating that we processed 100 emails this week using AI.
Include hashtags for #AI #Productivity #Automation. Status: pending.
```

```
Draft 3 LinkedIn posts for this week based on Business_Goals.md.
Each should focus on a different KPI or milestone. Save all as status: pending.
```

```
Post all approved LinkedIn posts now:
python D:\Digital_FTE_FINALE\linkedin_poster.py
```

```
Read Done/LINKEDIN_posted_*.md and tell me what we've posted to LinkedIn this week.
Summarize engagement topics and key messages.
```

---

## File Lifecycle
```
Needs_Action/LINKEDIN_{name}.md (status: pending)
    ↓ human sets status: approved
    ↓ python linkedin_poster.py
Done/LINKEDIN_posted_{timestamp}.md
```

## Logs
`Logs/linkedin_poster_YYYY-MM-DD.log`
