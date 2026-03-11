================================================================================
 GMAIL API SETUP GUIDE FOR WINDOWS
 gmail_watcher.py — AI Employee Vault
================================================================================

OVERVIEW
--------
This script uses OAuth 2.0 to read your Gmail. You need a credentials.json file
from Google Cloud Console. This is free for personal/small use.

================================================================================
STEP 1 — Create a Google Cloud Project
================================================================================

1. Open your browser and go to:
   https://console.cloud.google.com/

2. Sign in with the Google account whose Gmail you want to monitor.

3. At the top of the page, click the project dropdown (next to "Google Cloud").

4. Click "New Project".

5. Enter a project name (e.g. "AI Employee Vault") and click "Create".

6. Wait for the project to be created, then make sure it is selected in the
   top dropdown.

================================================================================
STEP 2 — Enable the Gmail API
================================================================================

1. In the left sidebar, go to:
   APIs & Services > Library

2. Search for "Gmail API".

3. Click on "Gmail API" in the results.

4. Click "Enable".

================================================================================
STEP 3 — Configure the OAuth Consent Screen
================================================================================

1. In the left sidebar, go to:
   APIs & Services > OAuth consent screen

2. Select "External" and click "Create".

3. Fill in the required fields:
   - App name: AI Employee Vault (or any name)
   - User support email: your Gmail address
   - Developer contact email: your Gmail address

4. Click "Save and Continue" through the Scopes page (no changes needed).

5. On the "Test users" page, click "Add Users" and add your Gmail address.

6. Click "Save and Continue", then "Back to Dashboard".

================================================================================
STEP 4 — Create OAuth 2.0 Credentials
================================================================================

1. In the left sidebar, go to:
   APIs & Services > Credentials

2. Click "+ Create Credentials" at the top.

3. Select "OAuth client ID".

4. For Application type, select "Desktop app".

5. Name it anything (e.g. "Gmail Watcher Desktop").

6. Click "Create".

7. A dialog will appear showing your Client ID and Secret.
   Click "Download JSON" (or the download icon on the right).

8. Rename the downloaded file to exactly:
   credentials.json

9. Move credentials.json to this folder:
   D:\Digital_FTE_FINALE\credentials.json

================================================================================
STEP 5 — Install Python Dependencies
================================================================================

Open Command Prompt (cmd) or PowerShell in D:\Digital_FTE_FINALE\ and run:

   pip install -r requirements.txt

If you have multiple Python versions, use:

   python -m pip install -r requirements.txt

================================================================================
STEP 6 — Run the Script for the First Time
================================================================================

1. Open Command Prompt in D:\Digital_FTE_FINALE\ and run:

   python gmail_watcher.py

2. A browser window will open automatically asking you to sign in to Google.

3. Sign in with the same Gmail account you want to monitor.

4. You will see a warning: "Google hasn't verified this app"
   Click "Advanced" > "Go to AI Employee Vault (unsafe)" — this is safe,
   it's your own app.

5. Click "Allow" to grant read access to Gmail.

6. The browser will show "The authentication flow has completed."
   You can close the browser tab.

7. The script will save a token.json file and begin polling Gmail every 120s.

================================================================================
STEP 7 — Run in the Background (Optional)
================================================================================

To run silently in the background on Windows, create a file called:
   run_watcher.bat

With this content:
   @echo off
   pythonw D:\Digital_FTE_FINALE\gmail_watcher.py

Then right-click run_watcher.bat > "Create shortcut", and drag the shortcut to:
   Start Menu > Startup folder

Or run manually via Task Scheduler for more control.

================================================================================
FILE REFERENCE
================================================================================

   credentials.json   — OAuth client credentials (from Google Cloud Console)
                        YOU must provide this file. Keep it private.

   token.json         — Auto-generated after first login. Refreshes automatically.
                        Delete this file to force re-login.

   processed_ids.json — Tracks which Gmail message IDs have been saved already.
                        Delete to re-process all current unread+important emails.

   Needs_Action/      — Emails are saved here as EMAIL_{gmail_id}.md

   Logs/              — Daily log files: gmail_watcher_YYYY-MM-DD.log

================================================================================
TROUBLESHOOTING
================================================================================

"credentials.json not found"
   -> Make sure the file is in D:\Digital_FTE_FINALE\ and named exactly
      credentials.json (not credentials(1).json or client_secret_xyz.json)

"Access blocked: This app's request is invalid"
   -> Make sure you added your Gmail address as a Test User in Step 3.

"Token has been expired or revoked"
   -> Delete token.json and re-run the script. A new login window will open.

"ModuleNotFoundError: No module named 'googleapiclient'"
   -> Run: pip install -r requirements.txt

Script stops or crashes silently
   -> Check Logs/gmail_watcher_YYYY-MM-DD.log for error details.

================================================================================
SECURITY NOTES
================================================================================

- credentials.json and token.json grant access to your Gmail.
  Never share them, commit them to git, or upload them anywhere.
- The script requests read-only Gmail access (gmail.readonly scope).
  It cannot send, delete, or modify any emails.
- If credentials are ever compromised, go to Google Cloud Console >
  Credentials and delete/regenerate the OAuth client immediately.

================================================================================
