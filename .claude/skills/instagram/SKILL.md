# Skill: Instagram Poster

## What This Skill Does
Posts approved social content to Instagram using Playwright browser automation. Supports feed posts (requires image) and story posts (auto-generates branded image with Pillow). Full Human-in-the-Loop: only `status: approved` files are posted.

## Script
`D:\Digital_FTE_FINALE\instagram_playwright_poster.py`

---

## Trigger Phrases
Use this skill when the user says things like:
- "Post to Instagram" / "Create an Instagram post"
- "Write an Instagram caption for [topic]"
- "Post an Instagram story" / "Create an IG story"
- "Publish to Instagram" / "Instagram feed post"
- "What have we posted on Instagram?" / "Check IG posts"
- "Post all approved Instagram content"

---

## Input Format
Post files saved to `Needs_Action/SOCIAL_{name}.md` with this exact frontmatter:

```yaml
---
title: Post Title
type: instagram
hashtags: "#AI #Business #Automation"
image_url: https://example.com/image.jpg
status: pending
---

Your caption goes here.

Hashtags from frontmatter are appended automatically.
```

**Feed vs Story logic:**
| Condition | Post type |
|-----------|-----------|
| `image_url` present (public HTTPS URL) | Feed post (photo + caption) |
| No `image_url` | Story post (auto-generated 1080×1920 branded image) |

**Rules:**
- `type` must be `instagram` or `both` to be picked up
- `status: pending` → skipped; `status: approved` → posted

---

## Output Format
| Output | Location | Description |
|--------|----------|-------------|
| Post files (pending) | `Needs_Action/SOCIAL_{name}.md` | Awaiting approval |
| Feed posts (archived) | `Done/SOCIAL_posted_ig_feed_{ts}_{name}.md` | After successful feed post |
| Story posts (archived) | `Done/SOCIAL_posted_ig_story_{ts}_{name}.md` | After successful story post |
| Session | `instagram_session.json` | Persistent browser login state |
| Generated story image | Temp file (auto-deleted after upload) | 1080×1920 JPEG with Pillow |

---

## Dependencies
| Dependency | Purpose |
|------------|---------|
| `requirements_instagram.txt` | playwright==1.58.0, Pillow>=10.0.0 |
| `python -m playwright install chromium` | Browser binary |
| `instagram_session.json` | Persistent login session (auto-created) |
| `facebook_session/` | Shared with Facebook poster (IG login via "Log in with Facebook") |
| Manual login | Required on first run (browser opens visibly) |
| Public image URL | Required for feed posts (Instagram downloads directly) |

---

## Error Handling
| Error | Action |
|-------|--------|
| Session expired / logged out | Delete `instagram_session.json`, re-run, log in manually |
| `image_url` returns 404 or is private | Post falls back to story; warn user that image URL must be public HTTPS |
| Pillow not installed | `pip install Pillow>=10.0.0` |
| Story upload selector changed | Instagram UI changes often — check `Logs/`; may need selector update |
| Feed post Next button not found | Instagram changed post flow — check `Logs/instagram_playwright_*.log` |
| 15-second rate limit between posts | Built-in — do not interrupt; let batch complete |
| No approved files found | Ensure `SOCIAL_*.md` has `type: instagram` or `type: both` AND `status: approved` |

---

## How to Post to Instagram

### Step 1 — Create a post file
Create `Needs_Action/SOCIAL_{name}.md` (see Input Format above).

### Step 2 — Human approves
Change `status: pending` → `status: approved`.

### Step 3 — Run the poster
```
python D:\Digital_FTE_FINALE\instagram_playwright_poster.py
```
- Picks up all `Needs_Action/SOCIAL_*.md` with `status: approved` and `type: instagram` or `type: both`
- Session stored in `instagram_session.json`
- **First run**: browser opens visibly — log in manually to Instagram, then press ENTER in terminal
- **Subsequent runs**: headless using saved session
- Feed posts: downloads image → uploads via file chooser → Next ×3 → caption → Share
- Story posts: generates image with Pillow → uploads to `/stories/create/` → "Your story"
- Archived to `Done/SOCIAL_posted_ig_{feed|story}_{timestamp}_{name}.md`

## Prerequisites
- `pip install -r requirements_instagram.txt`
- `python -m playwright install chromium`
- `requirements_instagram.txt` includes: `playwright==1.58.0`, `Pillow>=10.0.0`

---

## Post File Format

| Frontmatter field | Required | Description |
|-------------------|----------|-------------|
| `type`            | Yes      | `instagram` or `both` |
| `hashtags`        | Optional | Appended to caption |
| `image_url`       | Optional | Public HTTPS image URL → feed post. Omit → story post |
| `status`          | Yes      | `pending` = skip, `approved` = post |

---

## Template
Copy from: `Needs_Action/INSTAGRAM_POST_TEMPLATE.md`

---

## Example Prompts

```
Create an Instagram feed post about our AI automation milestone.
Use image_url: https://example.com/photo.jpg
Save to Needs_Action/SOCIAL_ig_milestone.md with type: instagram, status: pending.
```

```
Write an Instagram story post (no image needed) with a motivational quote
about AI and productivity. Save as SOCIAL_ig_story.md with type: instagram, status: pending.
```

```
Create a post that goes to both Facebook and Instagram.
type: both. Professional caption under 150 words. No image (story format for IG).
Status: pending.
```

```
Post all approved Instagram content now:
python D:\Digital_FTE_FINALE\instagram_playwright_poster.py
```

```
Check what we've posted to Instagram this week:
Read Done/SOCIAL_posted_ig_*.md and summarize post types and topics.
```

---

## File Lifecycle
```
Needs_Action/SOCIAL_{name}.md (status: pending)
    ↓ human sets status: approved
    ↓ python instagram_playwright_poster.py
Done/SOCIAL_posted_ig_{feed|story}_{timestamp}_{name}.md
```

## Notes
- Session reset: delete `instagram_session.json` to force re-login
- Pillow generates 1080×1920 JPEG for stories (white text on dark background)
- 15-second delay between consecutive posts

## Logs
`Logs/instagram_playwright_YYYY-MM-DD.log`
