================================================================================
 WHATSAPP WATCHER SETUP GUIDE FOR WINDOWS
 whatsapp_watcher.py — AI Employee Vault
================================================================================

OVERVIEW
--------
This script uses Playwright to automate a Chromium browser that opens
WhatsApp Web. On first run, you scan a QR code with your phone once.
The session is then saved permanently and the script runs headless forever.

No API keys required. Uses your existing WhatsApp account.

================================================================================
STEP 1 — Install Python dependencies
================================================================================

Open Command Prompt or PowerShell in D:\Digital_FTE_FINALE\ and run:

   pip install -r requirements_whatsapp.txt

This installs the Playwright Python library.

================================================================================
STEP 2 — Install the Chromium browser
================================================================================

Playwright needs to download its own Chromium binary. Run:

   playwright install chromium

This downloads ~200MB. Only needs to be done once.

If the above command is not found, try:

   python -m playwright install chromium

================================================================================
STEP 3 — First Run (QR Code Scan)
================================================================================

Run the script:

   python whatsapp_watcher.py

A Chromium browser window will open automatically and load WhatsApp Web.
You will see a QR code on screen.

On your Android or iPhone:
   1. Open WhatsApp
   2. Tap the three dots (Android) or Settings (iPhone)
   3. Tap "Linked Devices"
   4. Tap "Link a Device"
   5. Point your camera at the QR code on screen

Once scanned, WhatsApp Web will load and the script will say:
   "QR scanned. Session saved successfully."

The browser session is saved to:
   D:\Digital_FTE_FINALE\whatsapp_session\

You will NOT need to scan QR again unless:
   - You log out of WhatsApp Web manually
   - WhatsApp expires the session (rare, usually after ~14 days of no use)
   - You delete the whatsapp_session\ folder

================================================================================
STEP 4 — Normal Operation (Headless)
================================================================================

After the first QR scan, every subsequent run is fully headless
(no visible browser window). Just run:

   python whatsapp_watcher.py

The script will:
   - Detect the saved session in whatsapp_session\
   - Launch Chromium invisibly
   - Check for unread messages every 30 seconds
   - Save keyword-matched messages to Needs_Action\WHATSAPP_*.md

================================================================================
STEP 5 — Run in Background on Windows (Optional)
================================================================================

Option A: Background via pythonw (no console window)
   Create run_whatsapp.bat with this content:
      @echo off
      start "" pythonw D:\Digital_FTE_FINALE\whatsapp_watcher.py

Option B: Windows Task Scheduler (auto-start on login)
   1. Open Task Scheduler (search in Start Menu)
   2. Click "Create Basic Task"
   3. Name: WhatsApp Watcher
   4. Trigger: "When I log on"
   5. Action: Start a program
      Program: python
      Arguments: D:\Digital_FTE_FINALE\whatsapp_watcher.py
      Start in: D:\Digital_FTE_FINALE
   6. Click Finish

================================================================================
HOW MESSAGES ARE SAVED
================================================================================

When a message contains one of these keywords (case-insensitive):
   urgent, asap, invoice, payment, help, price, order

The script saves a file to:
   D:\Digital_FTE_FINALE\Needs_Action\WHATSAPP_{contact}_{timestamp}.md

Example filename:
   WHATSAPP_John_Smith_20260227_143022.md

Each file contains YAML frontmatter:
   ---
   type: whatsapp_message
   from: "John Smith"
   message_preview: "Hi, I need help with my invoice asap"
   received: "2026-02-27 14:30:22"
   keyword_matched: "invoice"
   status: unread
   ---

Duplicate detection:
   Processed message IDs are stored in processed_wa.json so the same
   message is never saved twice, even across script restarts.

================================================================================
LOG FILES
================================================================================

Daily logs are written to:
   D:\Digital_FTE_FINALE\Logs\whatsapp_watcher_YYYY-MM-DD.log

Check this file if something is not working as expected.

================================================================================
TROUBLESHOOTING
================================================================================

"No module named 'playwright'"
   → Run: pip install -r requirements_whatsapp.txt

"Executable doesn't exist" or Chromium not found
   → Run: playwright install chromium
   → Or:  python -m playwright install chromium

QR code not showing / blank browser
   → Make sure you have a stable internet connection
   → Try deleting whatsapp_session\ folder and re-running

Session expired (QR keeps appearing)
   → Script will automatically switch to visible mode
   → Delete whatsapp_session\ folder and scan QR again

Messages are not being saved
   → Check Logs\ for errors
   → Make sure the message contains one of the trigger keywords:
      urgent, asap, invoice, payment, help, price, order
   → Keywords are case-insensitive

Script crashes immediately
   → Run: playwright install chromium
   → Check Python version (3.9+ required): python --version

"Timeout" errors in the log
   → Normal during slow internet. The script auto-recovers.

WhatsApp says "This browser is not supported"
   → Delete whatsapp_session\ and restart. The user_agent is pre-set
      to appear as a normal Chrome browser.

================================================================================
KEYWORDS — HOW TO CHANGE THEM
================================================================================

Open whatsapp_watcher.py in any text editor and find this line near the top:

   KEYWORDS = ["urgent", "asap", "invoice", "payment", "help", "price", "order"]

Add or remove keywords inside the brackets, separated by commas.
Restart the script after saving.

================================================================================
SECURITY NOTES
================================================================================

- The whatsapp_session\ folder contains your WhatsApp login session.
  Do NOT share it, copy it to another PC, or upload it anywhere.
  Treat it like a password.

- The script only READS messages. It cannot send messages, delete
  messages, or modify your WhatsApp in any way.

- If the whatsapp_session\ folder is compromised, log out of all
  Linked Devices in WhatsApp → Settings → Linked Devices.

================================================================================
FILE REFERENCE
================================================================================

   whatsapp_watcher.py        — Main script
   requirements_whatsapp.txt  — Python dependencies
   whatsapp_session\          — Persistent browser session (auto-created)
   processed_wa.json          — Processed message dedup log (auto-created)
   Needs_Action\WHATSAPP_*.md — Saved matched messages
   Logs\whatsapp_watcher_*.log — Daily log files

================================================================================
