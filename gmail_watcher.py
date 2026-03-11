"""
gmail_watcher.py
Watches Gmail for unread+important emails every 120 seconds.
Saves each email as Needs_Action/EMAIL_{id}.md with YAML frontmatter.
Tracks processed IDs to avoid duplicates. Logs errors, never crashes.
"""

import os
import json
import time
import base64
import logging
import re
from datetime import datetime
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR        = Path(__file__).parent.resolve()
NEEDS_ACTION    = BASE_DIR / "Needs_Action"
LOGS_DIR        = BASE_DIR / "Logs"
TOKEN_FILE      = BASE_DIR / "token.json"
CREDENTIALS_FILE = BASE_DIR / "credentials.json"
PROCESSED_FILE  = BASE_DIR / "processed_ids.json"

POLL_INTERVAL   = 120   # seconds between checks
SCOPES          = ["https://www.googleapis.com/auth/gmail.readonly"]

# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

LOGS_DIR.mkdir(exist_ok=True)
NEEDS_ACTION.mkdir(exist_ok=True)

log_file = LOGS_DIR / f"gmail_watcher_{datetime.now().strftime('%Y-%m-%d')}.log"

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
# Processed ID tracking
# ---------------------------------------------------------------------------

def load_processed_ids() -> set:
    if PROCESSED_FILE.exists():
        try:
            with open(PROCESSED_FILE, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except Exception as e:
            log.warning(f"Could not load processed IDs, starting fresh: {e}")
    return set()


def save_processed_ids(ids: set) -> None:
    try:
        with open(PROCESSED_FILE, "w", encoding="utf-8") as f:
            json.dump(list(ids), f, indent=2)
    except Exception as e:
        log.error(f"Failed to save processed IDs: {e}")

# ---------------------------------------------------------------------------
# Gmail authentication
# ---------------------------------------------------------------------------

def get_gmail_service():
    creds = None

    if TOKEN_FILE.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        except Exception as e:
            log.warning(f"Could not load token.json: {e}")

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                log.info("Access token refreshed successfully.")
            except Exception as e:
                log.warning(f"Token refresh failed, re-authorising: {e}")
                creds = None

        if not creds:
            if not CREDENTIALS_FILE.exists():
                raise FileNotFoundError(
                    f"credentials.json not found at {CREDENTIALS_FILE}. "
                    "See README_GMAIL_SETUP.txt for setup instructions."
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_FILE), SCOPES
            )
            creds = flow.run_local_server(port=0)
            log.info("OAuth flow completed. Token saved.")

        with open(TOKEN_FILE, "w", encoding="utf-8") as token:
            token.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)

# ---------------------------------------------------------------------------
# Email helpers
# ---------------------------------------------------------------------------

def get_header(headers: list, name: str) -> str:
    for h in headers:
        if h.get("name", "").lower() == name.lower():
            return h.get("value", "")
    return ""


def decode_body(payload: dict) -> str:
    """Recursively extract plain-text body from a message payload."""
    mime_type = payload.get("mimeType", "")

    if mime_type == "text/plain":
        data = payload.get("body", {}).get("data", "")
        if data:
            return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")

    if mime_type == "text/html":
        data = payload.get("body", {}).get("data", "")
        if data:
            html = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
            # Strip HTML tags for a readable plain-text fallback
            return re.sub(r"<[^>]+>", "", html).strip()

    # Multipart: recurse into parts
    for part in payload.get("parts", []):
        result = decode_body(part)
        if result:
            return result

    return ""


def sanitize_yaml(value: str) -> str:
    """Escape double quotes and wrap value in quotes for YAML frontmatter."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def sanitize_filename(text: str, max_len: int = 60) -> str:
    """Remove characters illegal in Windows filenames."""
    safe = re.sub(r'[\\/*?:"<>|]', "_", text)
    return safe[:max_len].strip()

# ---------------------------------------------------------------------------
# Core: fetch and save emails
# ---------------------------------------------------------------------------

def fetch_unread_important(service, processed_ids: set) -> list:
    """
    Query Gmail for unread+important messages.
    Returns list of new message IDs not yet processed.
    """
    try:
        result = service.users().messages().list(
            userId="me",
            q="is:unread is:important",
            maxResults=50,
        ).execute()
    except HttpError as e:
        log.error(f"Gmail API error listing messages: {e}")
        return []

    messages = result.get("messages", [])
    new_ids = [m["id"] for m in messages if m["id"] not in processed_ids]
    return new_ids


def save_email_as_markdown(service, msg_id: str) -> bool:
    """Fetch full message and write to Needs_Action/EMAIL_{id}.md."""
    try:
        msg = service.users().messages().get(
            userId="me",
            id=msg_id,
            format="full",
        ).execute()
    except HttpError as e:
        log.error(f"Failed to fetch message {msg_id}: {e}")
        return False

    payload  = msg.get("payload", {})
    headers  = payload.get("headers", [])

    sender   = get_header(headers, "From")
    subject  = get_header(headers, "Subject") or "(no subject)"
    date_str = get_header(headers, "Date") or ""
    body     = decode_body(payload).strip()

    # Parse received timestamp
    try:
        internal_ms  = int(msg.get("internalDate", 0))
        received_dt  = datetime.utcfromtimestamp(internal_ms / 1000)
        received_iso = received_dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    except Exception:
        received_iso = date_str or "unknown"

    # Build YAML frontmatter
    frontmatter = (
        "---\n"
        f"type: email\n"
        f"from: {sanitize_yaml(sender)}\n"
        f"subject: {sanitize_yaml(subject)}\n"
        f"received: {sanitize_yaml(received_iso)}\n"
        f"status: unread\n"
        f"gmail_id: {sanitize_yaml(msg_id)}\n"
        "---\n"
    )

    body_section = body if body else "_No plain-text body available._"

    content = (
        f"{frontmatter}\n"
        f"# {subject}\n\n"
        f"**From:** {sender}  \n"
        f"**Received:** {received_iso}  \n\n"
        "---\n\n"
        f"{body_section}\n"
    )

    safe_subject = sanitize_filename(subject)
    filename = NEEDS_ACTION / f"EMAIL_{msg_id}.md"

    try:
        filename.write_text(content, encoding="utf-8")
        log.info(f"Saved: {filename.name}  |  From: {sender}  |  Subject: {subject}")
        return True
    except Exception as e:
        log.error(f"Failed to write {filename}: {e}")
        return False

# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def run_watcher():
    log.info("=" * 60)
    log.info("Gmail Watcher starting up.")
    log.info(f"Poll interval : {POLL_INTERVAL}s")
    log.info(f"Saving to     : {NEEDS_ACTION}")
    log.info(f"Logs at       : {log_file}")
    log.info("=" * 60)

    # Authenticate once at startup
    try:
        service = get_gmail_service()
        log.info("Gmail API authenticated successfully.")
    except FileNotFoundError as e:
        log.critical(str(e))
        return
    except Exception as e:
        log.critical(f"Authentication failed: {e}")
        return

    processed_ids = load_processed_ids()
    log.info(f"Loaded {len(processed_ids)} previously processed message IDs.")

    while True:
        try:
            log.info("Checking Gmail for unread+important messages...")
            new_ids = fetch_unread_important(service, processed_ids)

            if not new_ids:
                log.info("No new messages found.")
            else:
                log.info(f"Found {len(new_ids)} new message(s).")
                for msg_id in new_ids:
                    success = save_email_as_markdown(service, msg_id)
                    if success:
                        processed_ids.add(msg_id)
                        save_processed_ids(processed_ids)

        except HttpError as e:
            # Handle token expiry mid-loop — re-authenticate
            if e.resp.status in (401, 403):
                log.warning("Auth error mid-loop. Re-authenticating...")
                try:
                    service = get_gmail_service()
                    log.info("Re-authentication successful.")
                except Exception as re_e:
                    log.error(f"Re-authentication failed: {re_e}")
            else:
                log.error(f"Gmail API HTTP error: {e}")

        except Exception as e:
            # Catch-all: log and keep running
            log.error(f"Unexpected error during poll cycle: {e}", exc_info=True)

        log.info(f"Sleeping {POLL_INTERVAL}s until next check...\n")
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    run_watcher()
