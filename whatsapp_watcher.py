"""
whatsapp_watcher.py
Monitors WhatsApp Web for messages containing trigger keywords.
Saves matched messages to Needs_Action/ as markdown files.
Uses Playwright persistent context for automatic session management.

First run: browser opens visibly for QR scan → session saved.
Subsequent runs: headless mode, session restored automatically.
"""

import re
import time
import json
import shutil
import logging
from pathlib import Path
from datetime import datetime

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR      = Path(__file__).parent.resolve()
SESSION_DIR   = BASE_DIR / "whatsapp_session"
NEEDS_ACTION  = BASE_DIR / "Needs_Action"
LOGS_DIR      = BASE_DIR / "Logs"
PROCESSED_FILE = BASE_DIR / "processed_wa.json"

POLL_INTERVAL = 30   # seconds between scans
KEYWORDS      = ["urgent", "asap", "invoice", "payment", "help", "price", "order"]
WA_URL        = "https://web.whatsapp.com"

# WhatsApp Web data-testid selectors (more stable than class names)
SEL_QR        = '[data-testid="qr-container"], [data-testid="qrcode"], canvas[aria-label="Scan me!"]'
SEL_CHAT_LIST = '[data-testid="chat-list"]'
SEL_UNREAD    = '[data-testid="icon-unread-count"]'
SEL_CELL      = '[data-testid="cell-frame-container"]'

# Alternative chat list selectors tried in order if primary fails
_CHAT_SELECTORS = [
    '[data-testid="chat-list"]',
    'div[role="grid"]',
    '#pane-side',
    'div[aria-label="Chat list"]',
]
# Combined selector used in a single wait_for_selector call
SEL_CHAT_ANY = ", ".join(_CHAT_SELECTORS)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

LOGS_DIR.mkdir(exist_ok=True)
NEEDS_ACTION.mkdir(exist_ok=True)
SESSION_DIR.mkdir(exist_ok=True)

_log_file = LOGS_DIR / f"whatsapp_watcher_{datetime.now().strftime('%Y-%m-%d')}.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(_log_file, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Session detection
# ---------------------------------------------------------------------------

def session_exists() -> bool:
    """Return True when a substantial Chromium profile is already saved."""
    if not SESSION_DIR.exists():
        return False
    # A fresh/empty dir has ≤3 items; a real Chrome profile has hundreds
    return sum(1 for _ in SESSION_DIR.rglob("*")) > 30

# ---------------------------------------------------------------------------
# Processed-message tracking  (dedup across restarts)
# ---------------------------------------------------------------------------

def load_processed() -> set:
    if PROCESSED_FILE.exists():
        try:
            return set(json.loads(PROCESSED_FILE.read_text(encoding="utf-8")))
        except Exception as e:
            log.warning(f"Could not load processed IDs: {e}")
    return set()


def save_processed(ids: set) -> None:
    try:
        PROCESSED_FILE.write_text(json.dumps(list(ids)), encoding="utf-8")
    except Exception as e:
        log.error(f"Failed to save processed IDs: {e}")

# ---------------------------------------------------------------------------
# Keyword matching
# ---------------------------------------------------------------------------

def match_keyword(text: str) -> str | None:
    """Return first matched keyword (case-insensitive), or None."""
    lower = text.lower()
    for kw in KEYWORDS:
        if kw in lower:
            return kw
    return None

# ---------------------------------------------------------------------------
# Save matched message
# ---------------------------------------------------------------------------

def sanitize_yaml(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ") + '"'


def save_message(contact: str, message: str, keyword: str) -> None:
    now = datetime.now()
    ts_file = now.strftime("%Y%m%d_%H%M%S")
    ts_human = now.strftime("%Y-%m-%d %H:%M:%S")

    safe_contact = re.sub(r'[^\w\-]', '_', contact)[:40]
    filepath = NEEDS_ACTION / f"WHATSAPP_{safe_contact}_{ts_file}.md"

    preview = message[:300].replace("\n", " ")

    content = (
        "---\n"
        f"type: whatsapp_message\n"
        f"from: {sanitize_yaml(contact)}\n"
        f"message_preview: {sanitize_yaml(preview)}\n"
        f"received: {sanitize_yaml(ts_human)}\n"
        f"keyword_matched: {sanitize_yaml(keyword)}\n"
        f"status: unread\n"
        "---\n\n"
        f"# WhatsApp Message — {contact}\n\n"
        f"**From:** {contact}  \n"
        f"**Received:** {ts_human}  \n"
        f"**Keyword Matched:** `{keyword}`  \n\n"
        "---\n\n"
        f"{message}\n"
    )

    try:
        filepath.write_text(content, encoding="utf-8")
        log.info(f"Saved: {filepath.name}  |  From: {contact}  |  Keyword: {keyword}")
    except Exception as e:
        log.error(f"Failed to write {filepath}: {e}")

# ---------------------------------------------------------------------------
# Browser helpers
# ---------------------------------------------------------------------------

def launch_context(pw, headless: bool):
    """Launch a Playwright persistent Chromium context."""
    return pw.chromium.launch_persistent_context(
        user_data_dir=str(SESSION_DIR),
        headless=headless,
        slow_mo=50,
        args=[
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-blink-features=AutomationControlled",
            "--disable-infobars",
            "--disable-web-security",
            "--allow-running-insecure-content",
        ],
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        viewport={"width": 1360, "height": 900},
        locale="en-US",
        timezone_id="Asia/Karachi",
        ignore_default_args=["--enable-automation"],
    )


def _wait_for_chat_list(page, timeout: int = 120_000) -> bool:
    """
    Wait for any known chat-list selector to become visible.
    Tries all alternatives in one combined wait, then logs which matched.
    Returns True on success.
    """
    try:
        page.wait_for_selector(SEL_CHAT_ANY, timeout=timeout, state="visible")
    except PWTimeout:
        return False
    # Identify and log which selector matched
    for sel in _CHAT_SELECTORS:
        try:
            if page.query_selector(sel):
                log.info(f"WhatsApp loaded successfully (matched: {sel!r})")
                return True
        except Exception:
            continue
    log.info("WhatsApp loaded successfully")
    return True


def wait_for_login(page, headless: bool) -> bool:
    """
    Navigate to WA Web and wait for the user to be logged in.
    - Visible: may show QR → waits up to 3 min for user to scan.
    - After scan (or saved session): tries all chat-list selectors.
    Returns True if successfully logged in.
    """
    log.info("Loading WhatsApp Web...")
    try:
        page.wait_for_selector(f"{SEL_QR}, {SEL_CHAT_ANY}", timeout=120_000)
    except PWTimeout:
        log.error("WhatsApp Web did not load (timeout 120s).")
        return False

    if page.query_selector(SEL_QR):
        if headless:
            log.warning("QR code appeared in headless mode — session expired or invalid.")
            return False

        # Visible mode: instruct user to scan
        print("\n" + "=" * 60)
        print("  WHATSAPP QR CODE IS VISIBLE IN THE BROWSER WINDOW.")
        print("  Open WhatsApp on your phone → Linked Devices → Link a Device")
        print("  Scan the QR code now.")
        print("  Waiting up to 3 minutes...")
        print("=" * 60 + "\n")
        log.info("QR code visible. Waiting for scan (3 min max)...")

        try:
            # Wait up to 3 min for QR to be scanned (any chat selector to appear)
            page.wait_for_selector(SEL_CHAT_ANY, timeout=180_000)
            log.info("QR scanned. Waiting for chat list to fully load...")
            # Confirm fully visible with 60s grace using all fallback selectors
            if not _wait_for_chat_list(page, timeout=60_000):
                log.error("Chat list did not become visible after QR scan.")
                return False
            time.sleep(3)  # Let WhatsApp finish syncing
            return True
        except PWTimeout:
            log.error("QR code was not scanned within 3 minutes.")
            return False

    # No QR — session loaded directly; confirm with full selector check
    if not _wait_for_chat_list(page, timeout=120_000):
        log.error("Chat list not found after page load.")
        return False
    return True


def is_chat_list_visible(page) -> bool:
    try:
        for sel in _CHAT_SELECTORS:
            if page.query_selector(sel):
                return True
        return False
    except Exception:
        return False

# ---------------------------------------------------------------------------
# Core scanning logic — runs entirely via JS evaluate for reliability
# ---------------------------------------------------------------------------

_JS_GET_UNREAD_CHATS = """
() => {
    const results = [];
    const badges = document.querySelectorAll('[data-testid="icon-unread-count"]');

    for (const badge of badges) {
        // Walk up the DOM to find the chat container
        let node = badge;
        let container = null;
        for (let i = 0; i < 12; i++) {
            if (!node.parentElement) break;
            node = node.parentElement;
            if (node.getAttribute('data-testid') === 'cell-frame-container') {
                container = node;
                break;
            }
        }
        if (!container) continue;

        // Extract contact name
        const titleEl = container.querySelector('[data-testid="cell-frame-title"]');
        const contact = titleEl ? titleEl.innerText.trim() : '';
        if (!contact) continue;

        // Extract message preview (last line shown in the chat list)
        let preview = '';
        const infoEl = container.querySelector('[data-testid="cell-frame-info"]');
        if (infoEl) {
            // Skip status icons / "You:" prefixes
            const spans = infoEl.querySelectorAll('span[title], span[dir="auto"]');
            for (const s of spans) {
                const t = s.innerText.trim();
                if (t && t.length > 1 && !t.includes('You:')) {
                    preview = t;
                    break;
                }
            }
            if (!preview) preview = infoEl.innerText.trim();
        }

        results.push({ contact, preview });
    }
    return results;
}
"""

_JS_CLICK_CHAT = """
(contactName) => {
    const cells = document.querySelectorAll('[data-testid="cell-frame-container"]');
    for (const cell of cells) {
        const title = cell.querySelector('[data-testid="cell-frame-title"]');
        if (title && title.innerText.trim() === contactName) {
            cell.click();
            return true;
        }
    }
    return false;
}
"""

_JS_GET_LAST_MESSAGE = """
() => {
    // Try several selectors WhatsApp uses for message text
    const selectors = [
        '[data-testid="msg-container"] .selectable-text span[dir]',
        '[data-testid="conversation-panel-messages"] .selectable-text span[dir]',
        '.message-in .selectable-text span, .message-out .selectable-text span',
        '[data-testid="msg-text"]',
        'span.selectable-text[dir="ltr"], span.selectable-text[dir="rtl"]',
    ];

    for (const sel of selectors) {
        const els = document.querySelectorAll(sel);
        if (els.length > 0) {
            for (let i = els.length - 1; i >= 0; i--) {
                const text = els[i].innerText.trim();
                if (text && text.length > 0) return text;
            }
        }
    }
    return '';
}
"""


def poll_once(page, processed_ids: set) -> None:
    """Single poll cycle: scan unread chats, match keywords, save files."""
    log.info("Scanning for unread messages...")

    try:
        unread_chats = page.evaluate(_JS_GET_UNREAD_CHATS)
    except Exception as e:
        log.error(f"Failed to query chat list: {e}")
        return

    if not unread_chats:
        log.info("No unread messages found.")
        return

    log.info(f"Found {len(unread_chats)} unread chat(s).")

    for item in unread_chats:
        contact = item.get("contact", "Unknown")
        preview = item.get("preview", "")

        try:
            # Fast path: keyword in the preview snippet shown in chat list
            keyword = match_keyword(preview)

            # If preview matched OR preview is empty, open the chat for full text
            if keyword or not preview:
                clicked = page.evaluate(_JS_CLICK_CHAT, contact)
                if clicked:
                    time.sleep(2)  # Let chat messages render
                    full_msg = page.evaluate(_JS_GET_LAST_MESSAGE)
                else:
                    full_msg = preview

                if full_msg:
                    keyword = match_keyword(full_msg)
                else:
                    full_msg = preview
            else:
                full_msg = preview

            if not keyword:
                log.debug(f"No keyword match from {contact}: {preview[:60]!r}")
                continue

            # Dedup key: contact + first 60 chars of message + minute bucket
            dedup = f"{contact}|{full_msg[:60]}|{datetime.now().strftime('%Y%m%d%H%M')}"
            if dedup in processed_ids:
                log.debug(f"Already processed: {dedup!r}")
                continue

            save_message(contact, full_msg, keyword)
            processed_ids.add(dedup)
            save_processed(processed_ids)

        except Exception as e:
            log.error(f"Error processing chat from {contact!r}: {e}", exc_info=True)
            continue

# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def run_watcher() -> None:
    log.info("=" * 60)
    log.info("WhatsApp Watcher starting.")
    log.info(f"Keywords : {', '.join(KEYWORDS)}")
    log.info(f"Interval : {POLL_INTERVAL}s")
    log.info(f"Session  : {SESSION_DIR}")
    log.info(f"Saving to: {NEEDS_ACTION}")
    log.info("=" * 60)

    processed_ids = load_processed()
    log.info(f"Loaded {len(processed_ids)} previously processed message IDs.")

    # Always start visible — headless is unreliable for initial WA Web load.
    # Switches to headless only after a confirmed successful login.
    use_headless = False
    if session_exists():
        log.info("Saved session found. Starting visible to verify session is still valid.")
    else:
        log.info("No session found. Browser will open for QR code scan.")

    with sync_playwright() as pw:
        while True:          # outer restart loop
            context = None
            try:
                log.info(f"Launching browser (headless={use_headless})...")
                context = launch_context(pw, headless=use_headless)
                page = context.pages[0] if context.pages else context.new_page()

                try:
                    page.goto(WA_URL, wait_until="domcontentloaded", timeout=60_000)
                except PWTimeout:
                    log.error("Page load timed out. Retrying...")
                    raise

                logged_in = wait_for_login(page, use_headless)

                if not logged_in:
                    if use_headless:
                        log.warning("Headless login failed. Clearing saved session and switching to visible mode.")
                        try:
                            shutil.rmtree(SESSION_DIR, ignore_errors=True)
                            SESSION_DIR.mkdir(exist_ok=True)
                            log.info("Session folder cleared. Will re-authenticate via QR.")
                        except Exception as e:
                            log.error(f"Failed to clear session folder: {e}")
                        use_headless = False
                    else:
                        log.error("Login failed. Retrying in 60 seconds...")
                        time.sleep(60)
                    continue  # restart outer loop

                # Confirmed working — all future restarts can be headless
                use_headless = True

                # ── Inner poll loop ─────────────────────────────────────────
                consecutive_errors = 0
                while True:
                    try:
                        # Sanity-check: still on WhatsApp
                        if "web.whatsapp.com" not in page.url:
                            log.warning("Lost WhatsApp page. Navigating back...")
                            page.goto(WA_URL, wait_until="domcontentloaded", timeout=30_000)
                            time.sleep(3)

                        # Check for logout / QR reappearance
                        if not is_chat_list_visible(page):
                            if page.query_selector(SEL_QR):
                                log.warning("Session expired (QR reappeared). Switching to visible mode.")
                                use_headless = False
                                break   # break inner → restart outer with visible browser
                            log.warning("Chat list not visible. Reloading...")
                            page.reload(wait_until="domcontentloaded", timeout=30_000)
                            time.sleep(5)
                            consecutive_errors += 1
                            if consecutive_errors >= 5:
                                log.error("5 consecutive errors. Restarting browser.")
                                break
                            continue

                        poll_once(page, processed_ids)
                        consecutive_errors = 0

                    except PWTimeout:
                        log.warning("Playwright timeout during poll. Reloading page...")
                        consecutive_errors += 1
                        try:
                            page.reload(wait_until="domcontentloaded", timeout=30_000)
                        except Exception:
                            break
                        if consecutive_errors >= 5:
                            break

                    except Exception as e:
                        log.error(f"Unexpected poll error: {e}", exc_info=True)
                        consecutive_errors += 1
                        if consecutive_errors >= 5:
                            log.error("5 consecutive errors. Restarting browser.")
                            break

                    log.info(f"Sleeping {POLL_INTERVAL}s until next scan...\n")
                    time.sleep(POLL_INTERVAL)
                # ── end inner loop ───────────────────────────────────────────

            except Exception as e:
                log.error(f"Browser-level error: {e}", exc_info=True)
                log.info("Restarting browser in 30 seconds...")
                time.sleep(30)

            finally:
                if context:
                    try:
                        context.close()
                    except Exception:
                        pass


if __name__ == "__main__":
    run_watcher()
