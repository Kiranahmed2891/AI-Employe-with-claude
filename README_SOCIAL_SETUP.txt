================================================================================
 FACEBOOK & INSTAGRAM POSTER SETUP GUIDE
 facebook_instagram_poster.py — AI Employee Vault
================================================================================

OVERVIEW
--------
Posts approved SOCIAL_*.md files to your Facebook Page and/or Instagram
Business account using the Meta Graph API.

Human-in-the-Loop: only posts files with frontmatter  status: approved
Files with status: pending are completely ignored.

Workflow:
  1. Create a post file in Needs_Action/SOCIAL_*.md  (status: pending)
  2. Review the content
  3. Change status to approved when ready to publish
  4. Run: python facebook_instagram_poster.py
  5. File moves to Done/SOCIAL_posted_{timestamp}.md

================================================================================
PREREQUISITES
================================================================================

1. A Facebook Page (not a personal profile) that you manage as admin.

2. An Instagram Business or Creator Account connected to your Facebook Page.
   (Instagram personal accounts cannot use the Graph API)

3. A Meta Developer App with these products added:
   - Facebook Login for Business
   - Instagram Graph API

4. Python requests library:
   pip install requests

================================================================================
STEP 1 — Create a Meta Developer App
================================================================================

1. Go to: https://developers.facebook.com
   Log in with your Facebook account.

2. Click "My Apps" → "Create App"

3. Select "Business" as the app type → click Next

4. Enter an App Name (e.g. "AI Employee Social Poster") → Create App

5. From the App Dashboard, add these products:
   - Click "Add Product" → Facebook Login for Business → Set Up
   - Click "Add Product" → Instagram Graph API → Set Up

6. Note your App ID and App Secret (Dashboard → Settings → Basic)
   You will need these in Step 3.

================================================================================
STEP 2 — Get Your Page ID
================================================================================

METHOD A — From your Facebook Page URL:
  1. Go to your Facebook Page
  2. Click "About" in the left menu
  3. Scroll to the bottom — "Page ID" is listed there

METHOD B — From Meta Business Suite:
  1. Go to: https://business.facebook.com
  2. Select your Page → Settings → Page Info
  3. Page ID is shown at the bottom

METHOD C — From Graph API Explorer:
  1. Go to: https://developers.facebook.com/tools/explorer
  2. Select your app from the dropdown
  3. Make a GET request to: /me/accounts
  4. Find your page in the response — the "id" field is your Page ID

Note your Page ID. Example: 123456789012345
Enter it in social_config.env as: FB_PAGE_ID=123456789012345

================================================================================
STEP 3 — Get a Long-Lived Page Access Token
================================================================================

A Page Access Token is required to post on behalf of your Page.
The short-lived token expires in ~1 hour. You need a long-lived token.

--- STEP 3A: Get a short-lived User Token ---

1. Go to: https://developers.facebook.com/tools/explorer
2. Select your app in the "Meta App" dropdown
3. Click "Generate Access Token"
4. Grant these permissions:
   - pages_manage_posts      (required — post to Page)
   - pages_read_engagement   (required — read Page info)
   - instagram_basic         (required if using Instagram)
   - instagram_content_publish (required if using Instagram)
5. Copy the short-lived User Access Token shown

--- STEP 3B: Exchange for a long-lived User Token ---

Open this URL in your browser (replace values):

https://graph.facebook.com/v19.0/oauth/access_token
  ?grant_type=fb_exchange_token
  &client_id=YOUR_APP_ID
  &client_secret=YOUR_APP_SECRET
  &fb_exchange_token=YOUR_SHORT_LIVED_USER_TOKEN

Copy the access_token from the JSON response. This is a 60-day User Token.

--- STEP 3C: Get the Page Access Token ---

Open this URL (replace YOUR_PAGE_ID and YOUR_LONG_LIVED_USER_TOKEN):

https://graph.facebook.com/v19.0/YOUR_PAGE_ID
  ?fields=access_token
  &access_token=YOUR_LONG_LIVED_USER_TOKEN

Copy the access_token value from the response.
This is your PERMANENT Page Access Token — it never expires.

Enter it in social_config.env as: FB_ACCESS_TOKEN=the_token_here

================================================================================
STEP 4 — Get Your Instagram User ID
================================================================================

Your Instagram account must be:
  - A Business or Creator account (not personal)
  - Connected to the Facebook Page you're posting from

1. Go to: https://developers.facebook.com/tools/explorer
2. Select your app
3. Use your long-lived User Token from Step 3B
4. Make this GET request (replace YOUR_PAGE_ID):

   /YOUR_PAGE_ID?fields=instagram_business_account

5. The response will show: { "instagram_business_account": { "id": "17841..." } }
6. Copy the id value — that is your IG_USER_ID

Enter it in social_config.env as: IG_USER_ID=17841xxxxxxxxx

================================================================================
STEP 5 — Fill in social_config.env
================================================================================

Open D:\Digital_FTE_FINALE\social_config.env:

   FB_ACCESS_TOKEN=paste_your_permanent_page_token_here
   FB_PAGE_ID=your_numeric_page_id
   IG_USER_ID=your_numeric_instagram_user_id

Save the file. No quotes needed around values.

================================================================================
STEP 6 — Test Your Setup
================================================================================

Run this quick connection test:

   python -c "
import os
with open('D:/Digital_FTE_FINALE/social_config.env') as f:
    for line in f:
        if '=' in line:
            k,_,v = line.partition('=')
            os.environ[k.strip()] = v.strip()
import requests
r = requests.get(
    f'https://graph.facebook.com/v19.0/{os.environ[\"FB_PAGE_ID\"]}',
    params={'fields': 'name,id', 'access_token': os.environ['FB_ACCESS_TOKEN']}
)
print(r.json())
"

Expected output:
   {'name': 'Your Page Name', 'id': '12345...'}

If you see an error:
   → Check FB_ACCESS_TOKEN is the Page token (not User token)
   → Check FB_PAGE_ID is correct
   → Make sure pages_manage_posts permission was granted

================================================================================
CREATING A POST FILE
================================================================================

1. Copy the template:
   D:\Digital_FTE_FINALE\Needs_Action\SOCIAL_POST_TEMPLATE.md

2. Rename it to:
   SOCIAL_your_topic.md
   Example: SOCIAL_product_launch.md

3. Edit the frontmatter and content:

   ---
   type: both
   hashtags: "#AI #Automation #Business"
   image_url: https://example.com/path/to/image.jpg
   status: pending
   ---

   Excited to share something big we have been building...

   Three reasons this changes everything:
   1. It works 24/7
   2. It only acts with your approval
   3. It gets smarter every week

   What would you build with an AI Employee? 👇

4. Set status: approved when ready to publish

5. Run: python facebook_instagram_poster.py

================================================================================
POST TYPES
================================================================================

  type: facebook   — posts to Facebook Page only
  type: instagram  — posts to Instagram only (requires image_url)
  type: both       — posts to both platforms

INSTAGRAM REQUIREMENTS:
  - image_url is REQUIRED for Instagram (text-only posts are not supported)
  - The image must be publicly accessible via HTTPS
  - Supported formats: JPEG (recommended), PNG
  - Minimum size: 320x320 pixels
  - If image_url is missing and type is 'instagram' or 'both', Instagram is
    skipped with a warning (Facebook still posts if type is 'both')

FACEBOOK:
  - image_url is optional for Facebook — text-only posts are supported
  - Including an image generally increases reach

================================================================================
RUNNING THE POSTER
================================================================================

Manual run (posts all approved files then exits):
   python facebook_instagram_poster.py

Schedule with Task Scheduler (optional):
   1. Run setup_scheduler.ps1 to add it to Task Scheduler
   2. Or create a batch file and schedule it daily

After each run:
   - Posted files move to: Done/SOCIAL_posted_{timestamp}_{name}.md
   - The archived file contains the post content + posting results (post IDs)
   - Logs written to: Logs/social_poster_{date}.log

================================================================================
FILE REFERENCE
================================================================================

   facebook_instagram_poster.py         — Main posting script
   social_config.env                    — Your credentials (keep private)
   Needs_Action/SOCIAL_*.md             — Draft/approved posts
   Needs_Action/SOCIAL_POST_TEMPLATE.md — Copy this to create new posts
   Done/SOCIAL_posted_*.md              — Archive of published posts
   Logs/social_poster_{date}.log        — Daily logs

================================================================================
SECURITY NOTES
================================================================================

- social_config.env contains your Page Access Token.
  Do NOT share, upload to git, or move to another machine.

- The Page Access Token gives permission to post to your Facebook Page
  and Instagram account. Treat it like a password.

- To revoke access: Facebook → Settings → Apps and Websites → Remove the app
  OR: Meta Developer Dashboard → Your App → Delete

- Always review posts before setting status: approved.
  The script posts exactly what is in the file — no AI edits.

================================================================================
TROUBLESHOOTING
================================================================================

"FB_ACCESS_TOKEN not configured"
   → Fill in social_config.env with a real token (not the placeholder)

Facebook API error 190 (Invalid OAuth access token)
   → Your token has expired or is invalid
   → Repeat Step 3 to generate a new permanent Page Access Token
   → Make sure you're using the PAGE token, not the USER token

Facebook API error 200 (Permission error)
   → The token is missing pages_manage_posts permission
   → Regenerate the token and check all required permissions are granted

Instagram error 24 (Media type not supported)
   → image_url must be a publicly accessible HTTPS URL to a JPEG or PNG
   → The URL cannot be localhost, a private server, or a Google Drive link
   → Test: paste the image_url in your browser — if it shows the image, it works

Instagram error 10 (Permission error)
   → instagram_content_publish permission not granted
   → Also ensure the Instagram account is a Business or Creator account
   → Confirm the Instagram account is linked to the correct Facebook Page

Post silently skipped (no error)
   → status is not 'approved' in the frontmatter — check for typos
   → File name must start with SOCIAL_ and end in .md

================================================================================
