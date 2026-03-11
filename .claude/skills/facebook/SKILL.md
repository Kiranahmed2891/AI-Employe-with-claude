# Skill: Facebook Page Poster

## What This Skill Does
Creates social post files and posts approved ones to the Facebook Page using Playwright browser automation. No Meta API review required. Full Human-in-the-Loop: only `status: approved` files are posted.

## Script
`D:\Digital_FTE_FINALE\facebook_playwright_poster.py`

## Facebook Page
`https://www.facebook.com/4361913690734376`

---

## Trigger Phrases
Use this skill when the user says things like:
- "Post to Facebook" / "Create a Facebook post"
- "Write a Facebook post about [topic]"
- "Publish to our Facebook page"
- "What have we posted on Facebook?" / "Check Facebook posts"
- "Post all approved Facebook content"
- "Schedule a Facebook post" / "Draft Facebook content"

---

## Input Format
Post files saved to `Needs_Action/SOCIAL_{name}.md` with this exact frontmatter:

```yaml
---
title: Post Title
type: facebook
hashtags: "#AI #Business #Automation"
image_url: https://example.com/image.jpg
status: pending
---

Your post body goes here.

Write whatever you want to say.
The hashtags from frontmatter are appended automatically.
```

**Rules:**
- `type` must be `facebook` or `both` to be picked up
- `status: pending` → skipped; `status: approved` → posted
- `image_url` is optional (Facebook auto-embeds the linked image)
- Body = everything after closing `---`

---

## Output Format
| Output | Location | Description |
|--------|----------|-------------|
| Post files (pending) | `Needs_Action/SOCIAL_{name}.md` | Awaiting approval |
| Posted (archived) | `Done/SOCIAL_posted_fb_{ts}_{name}.md` | After successful post |
| Debug screenshot | `fb_debug_final.png` (vault root) | Confirms post appeared on Page |
| Session | `facebook_session/` | Persistent browser session |

---

## Dependencies
| Dependency | Purpose |
|------------|---------|
| `requirements_whatsapp.txt` | playwright==1.58.0 (shared dependency) |
| `python -m playwright install chromium` | Browser binary |
| `facebook_session/` | Persistent login session (auto-created) |
| Manual login | Required on first run (browser opens visibly) |

---

## Error Handling
| Error | Action |
|-------|--------|
| Session expired / logged out | Delete `facebook_session/` folder, re-run, log in manually |
| Promo/overlay dialog blocks post | Script auto-dismisses `div[aria-label="Not now"]` — check logs if it fails |
| Audience not set to Public | Script verifies "Public" before posting — check session permissions |
| Post not appearing | Check `fb_debug_final.png` screenshot; inspect `Logs/` |
| No approved files found | Ensure at least one `SOCIAL_*.md` has `type: facebook` or `type: both` AND `status: approved` |
| playwright install missing | `pip install -r requirements_whatsapp.txt && python -m playwright install chromium` |
| Facebook UI changes | Selectors may need updating — report to user with screenshot evidence |

---

## How to Post to Facebook

### Step 1 — Create a post file
Create `Needs_Action/SOCIAL_{name}.md` (see Input Format above).

### Step 2 — Human approves
Change `status: pending` → `status: approved`.

### Step 3 — Run the poster
```
python D:\Digital_FTE_FINALE\facebook_playwright_poster.py
```
- Picks up all `Needs_Action/SOCIAL_*.md` with `status: approved` and `type: facebook` or `type: both`
- Opens browser (first run: visible login → session saved to `facebook_session/`)
- Posts to the Facebook Page
- Dismisses audience selectors, hashtag dropdowns, promo dialogs automatically
- Takes final screenshot `fb_debug_final.png` to confirm post appeared
- Moves file to `Done/SOCIAL_posted_fb_{timestamp}_{name}.md`

## Prerequisites
- `pip install -r requirements_whatsapp.txt` (shares Playwright dependency)
- `python -m playwright install chromium`

---

## Post File Format

| Frontmatter field | Required | Description |
|-------------------|----------|-------------|
| `type`            | Yes      | `facebook`, `instagram`, or `both` |
| `hashtags`        | Optional | Appended at end of post |
| `image_url`       | Optional | Public HTTPS URL; Facebook auto-embeds |
| `status`          | Yes      | `pending` = skip, `approved` = post |

Body: everything after closing `---` is the post text.

---

## Template
Copy from: `Needs_Action/SOCIAL_POST_TEMPLATE.md`

---

## Example Prompts

```
Write a Facebook post announcing our AI Employee automation system is live.
Include 3 relevant hashtags. Save to Needs_Action/SOCIAL_launch.md with status: pending.
```

```
Create a Facebook post for Monday motivation. Keep it under 200 words,
professional but friendly tone. Save as SOCIAL_monday_motivation.md, status: pending.
```

```
Draft a Facebook post based on this week's completed tasks in Done/.
Highlight our top 3 achievements. Save with status: pending for my review.
```

```
Post all approved Facebook content now:
python D:\Digital_FTE_FINALE\facebook_playwright_poster.py
```

```
Check what Facebook posts we've made this week by reading Done/SOCIAL_posted_fb_*.md
and give me a summary of topics covered.
```

---

## File Lifecycle
```
Needs_Action/SOCIAL_{name}.md (status: pending)
    ↓ human sets status: approved
    ↓ python facebook_playwright_poster.py
Done/SOCIAL_posted_fb_{timestamp}_{name}.md
```

## Notes
- `type: both` → picked up by BOTH facebook and instagram posters
- Session is headless after first login (no window opens)
- Screenshot `fb_debug_final.png` saved in vault root after each run

## Logs
`Logs/` — check for any facebook_playwright errors
