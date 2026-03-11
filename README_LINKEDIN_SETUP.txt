================================================================================
 LINKEDIN POSTER SETUP GUIDE FOR WINDOWS
 linkedin_poster.py — AI Employee Vault
================================================================================

OVERVIEW
--------
This script reads approved LINKEDIN_*.md files from Needs_Action/ and posts
them to LinkedIn automatically using a Chromium browser.

HUMAN-IN-THE-LOOP SAFETY: The script ONLY posts files where the frontmatter
field "status" is set to "approved". Files with status "pending" or any other
value are completely ignored. You must manually change status to "approved"
before any post goes live.

================================================================================
STEP 1 — Install dependencies
================================================================================

Playwright is already installed if you set up the WhatsApp watcher.
If not, run:

   pip install -r requirements_linkedin.txt

Then install the Chromium browser binary (only needed once):

   python -m playwright install chromium

================================================================================
STEP 2 — First Run (Manual Login)
================================================================================

Run the script:

   python linkedin_poster.py

A Chromium browser window will open and load LinkedIn.

If you are not logged in, the console will print:
   LINKEDIN LOGIN REQUIRED.

In the browser window:
   1. Enter your LinkedIn email and password
   2. Complete any 2FA / CAPTCHA if prompted
   3. Once you see the LinkedIn feed, the script continues automatically

The session is saved to:
   D:\Digital_FTE_FINALE\linkedin_session\

You will NOT need to log in again unless:
   - LinkedIn forces a re-authentication (rare, happens after ~30 days)
   - You delete the linkedin_session\ folder
   - You log out of LinkedIn manually in the browser

================================================================================
STEP 3 — Create a Post File
================================================================================

A template is provided at:
   D:\Digital_FTE_FINALE\Needs_Action\LINKEDIN_post_template.md

To create a new post:

   1. Copy LINKEDIN_post_template.md to a new file in Needs_Action\
      Name it:  LINKEDIN_your_topic.md
      Example:  LINKEDIN_ai_employee_launch.md

   2. Edit the file with your content:

      ---
      title: "We just launched our AI Employee System"
      hashtags: "#AI #Automation #Business #ProductivityHack"
      status: pending
      ---

      Excited to share something we have been building...

      [write your full post content here]

      What do you think? Drop a comment below!

   3. When ready to publish, change "status: pending" to "status: approved"

   4. Run the script:
      python linkedin_poster.py

================================================================================
POST FILE FORMAT — DETAILED
================================================================================

Each post file is a Markdown file with YAML frontmatter.

FRONTMATTER FIELDS:
   title     — First line of your post (optional but recommended)
   hashtags  — Space or comma-separated hashtags appended at the end
   status    — Must be "approved" for the script to post it

POST BODY:
   Everything after the closing --- delimiter is the main post content.
   Write it as plain text. Line breaks are preserved.
   Emojis are supported. ✅ 🚀 💡

EXAMPLE FILE:

   ---
   title: "5 things I learned building an AI business assistant"
   hashtags: "#AI #Automation #Entrepreneur #TechTips"
   status: approved
   ---

   Last month I built an AI Employee system that runs 24/7.

   Here is what surprised me most:

   1. It catches urgent messages I would have missed
   2. It triages emails automatically
   3. It only posts to LinkedIn when I approve it

   The Human-in-the-Loop design is the most important feature.
   AI should amplify human decisions, not replace them.

   What would YOU automate first? 👇

FINAL POST CONSTRUCTED AS:
   {title}

   {body content}

   {hashtags}

================================================================================
STEP 4 — Run Automatically (Optional)
================================================================================

Option A: Run manually whenever you want to publish approved posts
   python linkedin_poster.py

Option B: Schedule with Windows Task Scheduler
   1. Open Task Scheduler (search Start menu)
   2. Create Basic Task → name it "LinkedIn Poster"
   3. Trigger: Daily at a specific time (e.g., 9:00 AM)
   4. Action: Start a program
      Program: python
      Arguments: D:\Digital_FTE_FINALE\linkedin_poster.py
      Start in: D:\Digital_FTE_FINALE
   5. Finish

Option C: Create a batch file
   Create post_linkedin.bat with:
      @echo off
      python D:\Digital_FTE_FINALE\linkedin_poster.py
      pause

================================================================================
WORKFLOW SUMMARY
================================================================================

1. Write post in Needs_Action\LINKEDIN_*.md  (status: pending)
2. Review post content
3. Change status to "approved" when ready
4. Run:  python linkedin_poster.py
5. Script posts to LinkedIn automatically
6. File moves to Done\LINKEDIN_posted_{timestamp}.md

The Done\ file is your permanent record of everything published.

================================================================================
TROUBLESHOOTING
================================================================================

"No approved posts found. Nothing to do."
   → Check that your .md file is in Needs_Action\ and starts with LINKEDIN_
   → Check that the frontmatter contains exactly:  status: approved
   → Make sure there are no extra spaces or quotes around "approved"

"Could not find 'Start a post' button"
   → LinkedIn may have updated their UI
   → Manually check if you are logged in by opening LinkedIn in the browser
   → Delete linkedin_session\ and re-run to force a fresh login

"Could not find post text editor"
   → This usually means the "Start a post" modal didn't fully open
   → Re-run the script — it will retry automatically next run

Post content is empty after posting
   → Make sure your post body comes AFTER the closing --- in the .md file
   → The content must not be empty between the frontmatter and end of file

LinkedIn keeps logging out
   → This can happen if LinkedIn detects automation
   → The slow_mo=60 setting reduces detection risk
   → If it persists, increase the delay by editing POST_DELAY in linkedin_poster.py

Session expired (login page appears on startup)
   → Delete linkedin_session\ folder and re-run for a fresh login:
      rmdir /s /q D:\Digital_FTE_FINALE\linkedin_session

"ModuleNotFoundError: No module named 'playwright'"
   → Run: pip install -r requirements_linkedin.txt
   → Then: python -m playwright install chromium

================================================================================
FILE REFERENCE
================================================================================

   linkedin_poster.py             — Main script
   requirements_linkedin.txt      — Python dependencies
   linkedin_session\              — Persistent browser session (auto-created)
   Needs_Action\LINKEDIN_*.md     — Draft posts (pending or approved)
   Done\LINKEDIN_posted_*.md      — Archive of published posts
   Logs\linkedin_poster_*.log     — Daily log files

================================================================================
SECURITY NOTES
================================================================================

- linkedin_session\ contains your LinkedIn login.
  Do NOT share, move to another PC, or upload it anywhere.

- The script can post to your LinkedIn profile. Always review posts
  before setting status: approved.

- If linkedin_session\ is compromised, log out of all LinkedIn sessions at:
  LinkedIn → Settings → Sign in & Security → Where You're Signed In

================================================================================
