================================================================================
 INSTAGRAM PLAYWRIGHT POSTER — SETUP GUIDE
 instagram_playwright_poster.py — AI Employee Vault
================================================================================

OVERVIEW
--------
Posts approved SOCIAL_*.md files to your Instagram account using browser
automation. No Meta API review required — uses the real Instagram web UI.

Post types:
  Feed post  — requires  image_url  in frontmatter (JPEG/PNG via public URL)
  Story post — no image_url; generates a branded image from your post text

Human-in-the-Loop: only files with  status: approved  are posted.

Workflow:
  1. Copy INSTAGRAM_POST_TEMPLATE.md → Needs_Action/SOCIAL_your_topic.md
  2. Write your caption and add image_url (or leave blank for a Story)
  3. Set  status: approved
  4. Run:  python instagram_playwright_poster.py
  5. File moves to Done/SOCIAL_posted_ig_{feed|story}_{timestamp}.md

================================================================================
PREREQUISITES
================================================================================

1. An Instagram Business or Creator account linked to your Facebook Page.
   (Personal accounts work but have limited features.)

2. The same Facebook account you use for facebook_playwright_poster.py.
   Instagram and Facebook share the same login in this vault.

3. Python packages:
   pip install -r requirements_instagram.txt

   This installs:
     playwright==1.58.0
     Pillow>=10.0.0     (only needed for text-only Story posts)

4. Playwright browser (already installed if you set up the Facebook poster):
   python -m playwright install chromium

================================================================================
FIRST RUN — INSTAGRAM LOGIN
================================================================================

The poster reuses the  facebook_session/  folder (same as the Facebook poster).
If Instagram is already logged in that browser profile, it starts headless
immediately. If not:

  1. Run:  python instagram_playwright_poster.py

  2. A Chromium browser window opens showing instagram.com/accounts/login/

  3. Click "Log in with Facebook"
     → Instagram will use your stored Facebook session to authenticate.
     → Approve any permission prompt that appears.

  4. Once the Instagram feed loads (Home page with posts), the script detects
     login and continues automatically.

  5. On the next run it will start headless — no browser window.

NOTE: If Instagram shows a "Save your login info?" prompt, click "Save".
NOTE: If a "Turn on Notifications" popup appears, click "Not Now".
      The script automatically dismisses these.

================================================================================
POST FILE FORMAT
================================================================================

Create files in  Needs_Action/  named  SOCIAL_*.md

--- Feed post (with image) ---

  ---
  type: instagram
  hashtags: "#AI #Automation #Business"
  image_url: https://yoursite.com/images/post.jpg
  status: approved
  ---

  Your caption goes here. Tell a story, share a tip, ask a question.

  The image must be:
    - A publicly accessible HTTPS URL
    - JPEG or PNG format
    - At least 320×320 pixels (1:1, 4:5, or 16:9 ratios work best)

--- Story post (text-only, no image_url) ---

  ---
  type: instagram
  hashtags: "#AI #Automation"
  status: approved
  ---

  This will become a Story with a branded background image auto-generated
  from your caption text.

--- Post to BOTH Facebook and Instagram ---

  ---
  type: both
  hashtags: "#AI #Automation"
  image_url: https://yoursite.com/image.jpg
  status: approved
  ---

  When type is "both":
    - facebook_playwright_poster.py  posts to your Facebook Page
    - instagram_playwright_poster.py posts to Instagram
  Run both scripts, or use start_all_watchers.bat to run both.

================================================================================
RUNNING THE POSTER
================================================================================

Post all approved Instagram files:
  python instagram_playwright_poster.py

After each run:
  - Posted files move to:  Done/SOCIAL_posted_ig_feed_{ts}_{name}.md
                           Done/SOCIAL_posted_ig_story_{ts}_{name}.md
  - Screenshots saved to:  Logs/ig_debug_*.png
  - Log file:              Logs/instagram_poster_{date}.log

================================================================================
STORY IMAGE GENERATION (TEXT-ONLY POSTS)
================================================================================

When no image_url is provided, the script generates a 1080×1920 JPEG:
  - Dark navy background (#12121E)
  - Your caption text centered in white
  - Light blue gradient strips top and bottom
  - "AI Employee Services" watermark at the bottom left

This requires Pillow:
  pip install Pillow

If Pillow is not installed and you try a text-only post, the script logs:
  "Pillow is required for text-only Story posts. Install it: pip install Pillow"

To customise the Story image appearance, edit _make_story_image() in
instagram_playwright_poster.py (BG_COLOR, TEXT_COLOR, ACCENT constants).

================================================================================
FILE REFERENCE
================================================================================

  instagram_playwright_poster.py        — Main posting script
  requirements_instagram.txt            — Python dependencies
  facebook_session/                     — Shared browser session (FB + IG)
  Needs_Action/SOCIAL_*.md             — Draft/approved posts
  Needs_Action/INSTAGRAM_POST_TEMPLATE.md — Copy this to create new posts
  Done/SOCIAL_posted_ig_*.md           — Archive of published posts
  Logs/instagram_poster_{date}.log     — Daily logs
  Logs/ig_debug_*.png                  — Debug screenshots

================================================================================
TROUBLESHOOTING
================================================================================

"No approved SOCIAL_*.md posts found"
  → Check that your file has  type: instagram  or  type: both
  → Check that  status: approved  (not pending)
  → File must start with  SOCIAL_  and end in  .md

"Could not find Instagram 'New post' Create button"
  → Instagram updated its UI — check ig_debug_00_logged_in.png
  → The Create/New post button may have a different aria-label
  → Report the issue and update _CREATE_SELS in instagram_playwright_poster.py

"Could not upload image"
  → Verify image_url is publicly accessible (paste it in a browser)
  → URL must be HTTPS, not a Google Drive or Dropbox link
  → Supported formats: JPEG, PNG

"Pillow is required for text-only Story posts"
  → Run:  pip install Pillow

Session expired / login loop
  → Delete  facebook_session/  folder and run again to re-authenticate
  → Make sure you log in with the Facebook account linked to your Instagram

Instagram shows "This action was blocked"
  → You may be posting too frequently. Wait a few hours and try again.
  → Increase INTER_DELAY in instagram_playwright_poster.py (default: 15s)

Post goes to Stories instead of Feed
  → Add  image_url  to the frontmatter — Feed posts require an image

================================================================================
SECURITY NOTES
================================================================================

- facebook_session/ contains your Instagram AND Facebook login cookies.
  Do NOT share, upload to git, or move to another machine.

- Treat it like a password — anyone with that folder can post as you.

- To revoke access: log out of Instagram in the browser, or change your
  Facebook password (this invalidates the session).

================================================================================
