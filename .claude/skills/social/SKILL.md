# Skill: Social Media Poster (Combined)

## What This Skill Does
Overview skill covering all social media posting. Facebook and Instagram each have their own dedicated scripts. This skill covers the shared SOCIAL_*.md file format and the combined workflow for posting to multiple platforms.

## Scripts
| Platform | Script |
|----------|--------|
| Facebook | `facebook_playwright_poster.py` |
| Instagram | `instagram_playwright_poster.py` |
| Facebook + Instagram (Graph API) | `facebook_instagram_poster.py` (requires Meta API review) |

---

## Trigger Phrases
Use this skill when the user says things like:
- "Create a social media post" / "Post to social media"
- "Write content for Facebook and Instagram"
- "Post to all platforms" / "Cross-post this content"
- "Draft this week's social posts" / "Create 5 social media posts"
- "What's our social media content plan?" / "Review social posts"
- "Post the approved social content" / "Run the social media posters"

---

## Input Format
Universal post file format — `Needs_Action/SOCIAL_{name}.md`:

```yaml
---
title: Post Title Here
type: facebook
hashtags: "#AI #Automation #Business"
image_url: https://example.com/image.jpg
status: pending
---

Post body goes here.

Write your content naturally.
Hashtags are appended automatically from the frontmatter field.
```

**Type field routing:**
| Value | Facebook poster | Instagram poster |
|-------|----------------|-----------------|
| `facebook` | Posts it | Skips it |
| `instagram` | Skips it | Posts it |
| `both` | Posts it | Posts it |

**Image rules:**
- Facebook: `image_url` optional (auto-embeds)
- Instagram feed: `image_url` required (public HTTPS)
- Instagram story: no `image_url` → Pillow generates 1080×1920 branded image

---

## Output Format
| Output | Location | Description |
|--------|----------|-------------|
| Post files (pending) | `Needs_Action/SOCIAL_{name}.md` | Content queue |
| Facebook posted | `Done/SOCIAL_posted_fb_{ts}_{name}.md` | Archived after FB post |
| Instagram feed posted | `Done/SOCIAL_posted_ig_feed_{ts}_{name}.md` | Archived after IG feed post |
| Instagram story posted | `Done/SOCIAL_posted_ig_story_{ts}_{name}.md` | Archived after IG story |
| FB debug screenshot | `fb_debug_final.png` | Confirmation screenshot |

---

## Dependencies
| Dependency | Purpose |
|------------|---------|
| `facebook` skill | Facebook-specific posting details and error handling |
| `instagram` skill | Instagram-specific posting details and error handling |
| `requirements_whatsapp.txt` | playwright==1.58.0 (shared by FB poster) |
| `requirements_instagram.txt` | playwright==1.58.0 + Pillow>=10.0.0 |
| `facebook_session/` | Facebook browser session |
| `instagram_session.json` | Instagram browser session |

---

## Error Handling
| Error | Action |
|-------|--------|
| File has wrong `type` for target script | Script silently skips — check frontmatter `type` value |
| File is `status: pending` | Script skips — human must change to `status: approved` |
| Both platforms fail | Check session files; may need re-login on both platforms |
| `image_url` broken for Instagram | IG feed post fails — either fix URL or remove for story format |
| Partial batch failure | Already-posted files archived; re-run handles remaining files safely |
| No SOCIAL_*.md files found | Create content first using example prompts below |

---

## Full Workflow

```
1. Claude creates Needs_Action/SOCIAL_{name}.md  (status: pending)
2. Human reviews content
3. Human changes status: pending → status: approved
4. Run poster script(s)
5. File archived to Done/
```

---

## Run Commands
```
# Facebook only
python D:\Digital_FTE_FINALE\facebook_playwright_poster.py

# Instagram only
python D:\Digital_FTE_FINALE\instagram_playwright_poster.py

# Both platforms (run both scripts)
python D:\Digital_FTE_FINALE\facebook_playwright_poster.py
python D:\Digital_FTE_FINALE\instagram_playwright_poster.py
```

---

## Example Prompts

```
Create a post for both Facebook and Instagram about our AI Employee launch.
type: both. Include an engaging caption and 5 relevant hashtags. status: pending.
```

```
Write 5 social media posts for this week based on Business_Goals.md.
Mix of facebook and instagram types. All status: pending for my approval.
One post per Q1 KPI we're tracking.
```

```
Create a Facebook-only post announcing our new service packages.
Keep it under 300 words, professional tone. Save to Needs_Action/SOCIAL_service_packages.md.
```

```
Create an Instagram story post (no image, type: instagram, no image_url)
with a motivational quote about business automation. Keep text under 100 words.
```

```
Read Done/SOCIAL_posted_*.md and summarize all social media activity this week.
Show: platform, date, topic, and estimated engagement type (informational/promotional/inspirational).
```

```
We just hit a milestone — 100 automated emails processed.
Create a celebratory post for both platforms. Enthusiastic but professional. status: pending.
```

---

## Template
Copy from: `Needs_Action/SOCIAL_POST_TEMPLATE.md`

## Config
`social_config.env` — FB_ACCESS_TOKEN, FB_PAGE_ID, IG_USER_ID (for Graph API version)

## Session Files
- `facebook_session/` + `facebook_session.json` — Facebook browser session
- `instagram_session.json` — Instagram browser session

## Done File Naming
| Platform | Done file pattern |
|----------|------------------|
| Facebook | `Done/SOCIAL_posted_fb_{ts}_{name}.md` |
| Instagram feed | `Done/SOCIAL_posted_ig_feed_{ts}_{name}.md` |
| Instagram story | `Done/SOCIAL_posted_ig_story_{ts}_{name}.md` |
