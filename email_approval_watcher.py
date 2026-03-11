"""
email_approval_watcher.py
Watches Approved/ for SEND_EMAIL_*.md files and sends them via Gmail API.

Workflow:
  1. email_mcp_server.py creates Pending_Approval/SEND_EMAIL_{ts}.md
  2. Human reviews content and moves file to Approved/
  3. This watcher detects it, sends the email via Gmail, moves file to Done/
  4. All activity logged to Logs/email_mcp_{date}.log

Auth: Uses token_send.json (gmail.send scope).
      Separate from gmail_watcher.py's token.json (gmail.readonly scope).
      First run opens browser for authorization — token is saved automatically.
"""

import base64
import logging
import re
import shutil
import time
from datetime import datetime
from email.mime.text import MIMEText
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR         = Path(__file__).parent.resolve()
APPROVED_DIR     = BASE_DIR / "Approved"
DONE_DIR         = BASE_DIR / "Done"
REJECTED_DIR     = BASE_DIR / "Rejected"
LOGS_DIR         = BASE_DIR / "Logs"

TOKEN_FILE       = BASE_DIR / "token_send.json"
CREDENTIALS_FILE = BASE_DIR / "credentials.json"

POLL_INTERVAL    = 10   # seconds between checks
SCOPES           = ["https://www.googleapis.com/auth/gmail.send"]

for d in [APPROVED_DIR, DONE_DIR, REJECTED_DIR, LOGS_DIR]:
    d.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

log_file = LOGS_DIR / f"email_mcp_{datetime.now().strftime('%Y-%m-%d')}.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_file, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Gmail authentication (send scope)
# ---------------------------------------------------------------------------

def get_gmail_send_service():
    creds = None

    if TOKEN_FILE.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        except Exception as e:
            log.warning(f"Could not load token_send.json: {e}")

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                log.info("Send token refreshed successfully.")
            except Exception as e:
                log.warning(f"Token refresh failed, re-authorising: {e}")
                creds = None

        if not creds:
            if not CREDENTIALS_FILE.exists():
                raise FileNotFoundError(
                    f"credentials.json not found at {CREDENTIALS_FILE}. "
                    "See README_EMAIL_MCP.txt for setup instructions."
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_FILE), SCOPES
            )
            creds = flow.run_local_server(port=0)
            log.info("OAuth send flow completed. token_send.json saved.")

        with open(TOKEN_FILE, "w", encoding="utf-8") as f:
            f.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)

# ---------------------------------------------------------------------------
# Frontmatter parser
# ---------------------------------------------------------------------------

def parse_frontmatter(raw: str) -> dict:
    """Extract key: value pairs from YAML frontmatter block."""
    parts = re.split(r"^---\s*$", raw, maxsplit=2, flags=re.MULTILINE)
    if len(parts) < 3:
        return {}
    fm_block = parts[1]
    result = {}
    for line in fm_block.splitlines():
        m = re.match(r'^(\w+):\s*"?(.+?)"?\s*$', line)
        if m:
            result[m.group(1)] = m.group(2)
    return result

# ---------------------------------------------------------------------------
# Email building and sending
# ---------------------------------------------------------------------------

def build_mime_message(to: str, subject: str, body: str, cc: str = "") -> dict:
    msg = MIMEText(body, "plain", "utf-8")
    msg["to"]      = to
    msg["subject"] = subject
    if cc:
        msg["cc"] = cc
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")
    return {"raw": raw}


def send_gmail(service, to: str, subject: str, body: str, cc: str = "") -> str:
    """Send email and return Gmail message ID on success."""
    mime_msg = build_mime_message(to, subject, body, cc)
    result   = service.users().messages().send(userId="me", body=mime_msg).execute()
    return result.get("id", "unknown")

# ---------------------------------------------------------------------------
# Process a single approved file
# ---------------------------------------------------------------------------

def extract_body(raw: str) -> str:
    """Extract the email body text from the approval file content."""
    # After the frontmatter (second ---), find **Email Body:** section
    parts = re.split(r"^---\s*$", raw, maxsplit=2, flags=re.MULTILINE)
    if len(parts) < 3:
        return ""
    body_section = parts[2]
    match = re.search(r"\*\*Email Body:\*\*\s+(.+?)(?:\n---|\Z)", body_section, re.DOTALL)
    if match:
        return match.group(1).strip()
    # Fallback: return everything in the body section stripped of markdown headers
    return body_section.strip()


def process_approved_file(service, file_path: Path) -> bool:
    """
    Parse, send, and archive one SEND_EMAIL_*.md file.
    Returns True on success, False on failure (file moved to Rejected/).
    """
    log.info(f"Processing: {file_path.name}")

    try:
        raw = file_path.read_text(encoding="utf-8")
    except Exception as e:
        log.error(f"Could not read {file_path.name}: {e}")
        return False

    fm      = parse_frontmatter(raw)
    to      = fm.get("to", "").strip()
    subject = fm.get("subject", "").strip()
    cc      = fm.get("cc", "").strip()
    body    = extract_body(raw)

    # Validate required fields
    errors = []
    if not to:
        errors.append("missing 'to' address")
    if not subject:
        errors.append("missing 'subject'")
    if not body:
        errors.append("empty body")

    if errors:
        reason = ", ".join(errors)
        log.error(f"{file_path.name} rejected — {reason}")
        dest = REJECTED_DIR / file_path.name
        shutil.move(str(file_path), str(dest))
        return False

    log.info(f"Sending email | To: {to} | Subject: {subject} | CC: {cc or '(none)'}")

    try:
        msg_id = send_gmail(service, to, subject, body, cc)
        log.info(f"Email sent. Gmail message ID: {msg_id}")
    except HttpError as e:
        log.error(f"Gmail API error: {e}")
        return False
    except Exception as e:
        log.error(f"Unexpected error sending email: {e}")
        return False

    # Archive to Done/
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest_name = f"EMAIL_SENT_{timestamp}_{file_path.stem}.md"
    dest      = DONE_DIR / dest_name
    try:
        shutil.move(str(file_path), str(dest))
        log.info(f"Archived to Done/{dest_name}")
    except Exception as e:
        log.error(f"Could not archive to Done/: {e}")

    return True

# ---------------------------------------------------------------------------
# Main watcher loop
# ---------------------------------------------------------------------------

def run_watcher():
    log.info("=" * 60)
    log.info("Email Approval Watcher starting.")
    log.info(f"Watching  : {APPROVED_DIR}")
    log.info(f"Poll every: {POLL_INTERVAL}s")
    log.info(f"Logs at   : {log_file}")
    log.info("=" * 60)

    try:
        service = get_gmail_send_service()
        log.info("Gmail send API authenticated successfully.")
    except FileNotFoundError as e:
        log.critical(str(e))
        return
    except Exception as e:
        log.critical(f"Authentication failed: {e}")
        return

    while True:
        try:
            approved_files = sorted(APPROVED_DIR.glob("SEND_EMAIL_*.md"))

            if not approved_files:
                log.debug("No approved email files. Waiting...")
            else:
                log.info(f"Found {len(approved_files)} approved email(s) to send.")
                for file_path in approved_files:
                    success = process_approved_file(service, file_path)
                    if not success:
                        log.warning(f"Failed to process {file_path.name}.")

        except HttpError as e:
            if e.resp.status in (401, 403):
                log.warning("Auth error — re-authenticating...")
                try:
                    service = get_gmail_send_service()
                    log.info("Re-authentication successful.")
                except Exception as re_e:
                    log.error(f"Re-authentication failed: {re_e}")
            else:
                log.error(f"Gmail API HTTP error: {e}")

        except Exception as e:
            log.error(f"Unexpected error in watcher loop: {e}", exc_info=True)

        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    run_watcher()
