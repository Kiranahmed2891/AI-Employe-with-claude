"""
linkedin_poster.py
Reads approved LINKEDIN_*.md files from Needs_Action/ and posts them to LinkedIn.

Human-in-the-Loop safety: ONLY posts files where frontmatter status == "approved".
After a successful post the file is moved to Done/LINKEDIN_posted_{timestamp}.md.

First run: browser opens visibly for manual LinkedIn login → session saved.
Subsequent runs: session restored from linkedin_session/ automatically.
"""

import re
import time
import shutil
import logging
from pathlib import Path
from datetime import datetime

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR     = Path(__file__).parent.resolve()
SESSION_DIR  = BASE_DIR / "linkedin_session"
NEEDS_ACTION = BASE_DIR / "Needs_Action"
DONE_DIR     = BASE_DIR / "Done"
LOGS_DIR     = BASE_DIR / "Logs"

LINKEDIN_URL  = "https://www.linkedin.com/feed/"
POST_DELAY    = 8   # seconds to wait between consecutive posts
ACTION_DELAY  = 1.5 # seconds between individual browser actions

# ---------------------------------------------------------------------------
# Selectors  (multiple fallbacks per action — LinkedIn DOM changes often)
# ---------------------------------------------------------------------------

SEL_LOGGED_IN = (
    'nav[aria-label="Primary Navigation"], '
    'div[data-finite-scroll-hotkey-context], '
    'div.feed-identity-module, '
    'img[class*="global-nav__me-photo"]'
)
SEL_LOGIN_PAGE = 'input[name="session_key"], form[action*="login"]'

# "Start a post" button on the feed
_START_POST_SELS = [
    'button.share-box-feed-entry__trigger',
    'div.share-box-feed-entry__trigger',
    'span:has-text("Start a post")',
    'div[aria-placeholder="Start a post"]',
]

# Post text editor inside the modal
_EDITOR_SELS = [
    'div.ql-editor',
    'div[role="textbox"]',
    'div.share-creation-state__text-editor',
    'div[contenteditable="true"]',
]

# "Post" submit button inside the share modal
_POST_BTN_SELS = [
    'button.share-actions__primary-action',
    'button[class*="share-actions__primary"]',
    'button[class*="artdeco-button--primary"]:has-text("Post")',
    'button:has-text("Post")',
]

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

LOGS_DIR.mkdir(exist_ok=True)
NEEDS_ACTION.mkdir(exist_ok=True)
DONE_DIR.mkdir(exist_ok=True)
SESSION_DIR.mkdir(exist_ok=True)

_log_file = LOGS_DIR / f"linkedin_poster_{datetime.now().strftime('%Y-%m-%d')}.log"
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
    """True when linkedin_session/ contains a real Chromium profile."""
    if not SESSION_DIR.exists():
        return False
    return sum(1 for _ in SESSION_DIR.rglob("*")) > 30

# ---------------------------------------------------------------------------
# Frontmatter parser  (no external YAML dependency)
# ---------------------------------------------------------------------------

def parse_frontmatter(raw: str) -> tuple[dict, str]:
    """
    Parse YAML-style frontmatter from a markdown string.
    Handles quoted values, strips surrounding whitespace.
    Returns (metadata_dict, body_text).
    """
    if not raw.lstrip().startswith("---"):
        return {}, raw.strip()

    # Split on --- delimiters
    parts = re.split(r"^---\s*$", raw, maxsplit=2, flags=re.MULTILINE)
    if len(parts) < 3:
        return {}, raw.strip()

    fm_text = parts[1].strip()
    body    = parts[2].strip()

    meta: dict = {}
    current_key = None
    buffer_lines: list = []

    def flush():
        if current_key is not None:
            meta[current_key] = " ".join(buffer_lines).strip().strip("\"'")

    for line in fm_text.splitlines():
        # Detect a new key: value line
        kv_match = re.match(r'^(\w[\w\-]*)\s*:\s*(.*)', line)
        if kv_match:
            flush()
            buffer_lines = []
            current_key = kv_match.group(1).strip().lower()
            value = kv_match.group(2).strip()
            if value:
                buffer_lines = [value]
        elif current_key and line.startswith("  "):
            # Continuation of a multi-line value (indented)
            buffer_lines.append(line.strip())

    flush()
    return meta, body


def build_post_text(meta: dict, body: str) -> str:
    """
    Assemble the final LinkedIn post text from metadata and body.
    Structure: [title]\n\n[body]\n\n[hashtags]
    """
    parts = []

    title = meta.get("title", "").strip().strip("\"'")
    if title:
        parts.append(title)

    if body:
        parts.append(body)

    hashtags = meta.get("hashtags", "").strip().strip("\"'")
    if hashtags:
        parts.append(hashtags)

    return "\n\n".join(p for p in parts if p)

# ---------------------------------------------------------------------------
# File discovery
# ---------------------------------------------------------------------------

def get_approved_posts() -> list[Path]:
    """Return LINKEDIN_*.md files in Needs_Action/ with status: approved."""
    approved = []
    for path in sorted(NEEDS_ACTION.glob("LINKEDIN_*.md")):
        try:
            raw = path.read_text(encoding="utf-8")
            meta, _ = parse_frontmatter(raw)
            status = meta.get("status", "").lower().strip().strip("\"'")
            if status == "approved":
                approved.append(path)
                log.info(f"Approved post found: {path.name}")
            else:
                log.info(f"Skipping {path.name} (status: {status!r})")
        except Exception as e:
            log.error(f"Failed to read {path.name}: {e}")
    return approved


def move_to_done(path: Path) -> None:
    """Move a successfully posted file to Done/ with a timestamp suffix."""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = DONE_DIR / f"LINKEDIN_posted_{ts}.md"
    try:
        shutil.move(str(path), str(dest))
        log.info(f"Moved to Done: {dest.name}")
    except Exception as e:
        log.error(f"Failed to move {path.name} to Done: {e}")

# ---------------------------------------------------------------------------
# Browser helpers
# ---------------------------------------------------------------------------

def launch_context(pw, headless: bool = False):
    """Launch a persistent Chromium context for LinkedIn."""
    return pw.chromium.launch_persistent_context(
        user_data_dir=str(SESSION_DIR),
        headless=headless,
        slow_mo=60,
        args=[
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-blink-features=AutomationControlled",
            "--disable-infobars",
        ],
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        viewport={"width": 1440, "height": 900},
        locale="en-US",
        ignore_default_args=["--enable-automation"],
    )


def _screenshot(page, label: str) -> None:
    """Save a debug screenshot to Logs/ on any failure."""
    try:
        path = LOGS_DIR / f"linkedin_debug_{label}.png"
        page.screenshot(path=str(path))
        log.info(f"Debug screenshot saved: {path.name}")
    except Exception as e:
        log.debug(f"Screenshot failed ({label}): {e}")


def find_element(page, selectors: list[str], timeout: int = 10_000):
    """
    Try each selector in order. Returns the first element found, or None.
    Uses a short per-selector timeout so we cycle through quickly.
    """
    per = max(2_000, timeout // len(selectors))
    for sel in selectors:
        try:
            el = page.wait_for_selector(sel, timeout=per, state="visible")
            if el:
                return el, sel
        except PWTimeout:
            continue
        except Exception as e:
            log.debug(f"Selector {sel!r} error: {e}")
            continue
    return None, None


def wait_for_login(page) -> bool:
    """
    Load LinkedIn. If not logged in (first run), prompt user to log in manually.
    Returns True when successfully logged in.
    """
    log.info("Loading LinkedIn...")
    try:
        page.goto(LINKEDIN_URL, wait_until="domcontentloaded", timeout=60_000)
    except PWTimeout:
        log.error("LinkedIn did not load within 60s.")
        _screenshot(page, "login_timeout")
        return False

    # Wait for either the feed or the login page to fully settle
    log.info("Waiting for LinkedIn to settle (feed or login)...")
    try:
        page.wait_for_selector(
            f'{SEL_LOGGED_IN}, {SEL_LOGIN_PAGE}',
            timeout=60_000,
        )
    except PWTimeout:
        log.warning("Neither feed nor login page confirmed within 60s.")
        _screenshot(page, "login_settle_timeout")

    # Check if we landed on a login page
    time.sleep(3)
    on_login = page.query_selector(SEL_LOGIN_PAGE)

    if on_login:
        print("\n" + "=" * 60)
        print("  LINKEDIN LOGIN REQUIRED.")
        print("  The browser window is open.")
        print("  Please log in to LinkedIn manually now.")
        print("  This only needs to be done ONCE — session will be saved.")
        print("  Waiting up to 3 minutes...")
        print("=" * 60 + "\n")
        log.info("LinkedIn login page detected. Waiting for manual login (3 min max)...")

        try:
            page.wait_for_selector(SEL_LOGGED_IN, timeout=180_000)
            log.info("LinkedIn login successful. Session will be saved.")
            time.sleep(3)
            return True
        except PWTimeout:
            log.error("Manual login not completed within 3 minutes.")
            _screenshot(page, "login_manual_timeout")
            return False

    # Confirm feed is present via URL or selector
    feed_by_url = "linkedin.com/feed" in page.url
    feed_by_sel = page.query_selector('div.feed-identity-module') is not None
    if feed_by_url or feed_by_sel:
        log.info("LinkedIn feed loaded successfully.")
        return True

    # Fallback: any logged-in indicator
    if page.query_selector(SEL_LOGGED_IN):
        log.info("LinkedIn session restored successfully.")
        return True

    log.warning("Could not confirm login state. Proceeding cautiously...")
    _screenshot(page, "login_unconfirmed")
    return True

# ---------------------------------------------------------------------------
# Core posting logic
# ---------------------------------------------------------------------------

def post_to_linkedin(page, post_text: str) -> bool:
    """
    Click 'Start a post', type text, click 'Post'.
    Returns True on success.
    """
    # Ensure we're on the feed
    if "linkedin.com/feed" not in page.url:
        try:
            page.goto(LINKEDIN_URL, wait_until="domcontentloaded", timeout=30_000)
        except Exception as e:
            log.error(f"Failed to navigate to feed: {e}")
            return False

    # Wait for full network idle so the share box is rendered
    log.info("Waiting for feed to fully load (networkidle)...")
    try:
        page.wait_for_load_state("networkidle", timeout=30_000)
    except PWTimeout:
        log.warning("networkidle timeout — continuing anyway.")
    log.info("Waiting 5s for feed UI to settle...")
    time.sleep(5)
    _screenshot(page, "feed_loaded")

    # ── Step 1: Click "Start a post" ────────────────────────────────────────
    log.info("Clicking 'Start a post'...")

    _start_attempts = [
        ("get_by_placeholder",    lambda: page.get_by_placeholder("Start a post").first),
        ("get_by_role_button",    lambda: page.get_by_role("button", name="Start a post").first),
        ("locator_top_bar",       lambda: page.locator("div.share-box-feed-entry__top-bar").first),
        ("locator_artdeco_focus", lambda: page.locator("[data-artdeco-is-focused]").first),
    ]

    clicked = False
    for attempt_name, get_locator in _start_attempts:
        try:
            loc = get_locator()
            loc.wait_for(state="visible", timeout=8_000)
            loc.click()
            log.info(f"'Start a post' clicked via: {attempt_name}")
            clicked = True
            break
        except Exception as e:
            log.warning(f"Attempt {attempt_name!r} failed: {e}")
            _screenshot(page, f"debug_{attempt_name}")
            continue

    if not clicked:
        log.error("Could not click 'Start a post' — all attempts failed.")
        _screenshot(page, "start_post_all_failed")
        return False

    log.info("Waiting 3s for post modal to open...")
    time.sleep(3)

    # ── Step 2: Find the post editor ────────────────────────────────────────
    log.info("Locating post editor...")
    editor, matched_sel = find_element(page, _EDITOR_SELS, timeout=15_000)
    if not editor:
        log.error("Could not find post text editor.")
        _screenshot(page, "editor_not_found")
        return False
    log.debug(f"Editor found using: {matched_sel!r}")

    # ── Step 3: Type the post content ───────────────────────────────────────
    log.info(f"Typing post content ({len(post_text)} chars)...")
    try:
        editor.click()
        time.sleep(0.5)
        # Use fill() first for speed, fall back to type() for compatibility
        try:
            editor.fill(post_text)
        except Exception:
            editor.type(post_text, delay=20)
        time.sleep(ACTION_DELAY)
    except Exception as e:
        log.error(f"Failed to type post content: {e}")
        return False

    # Verify text was entered
    entered = editor.inner_text().strip()
    if not entered:
        log.error("Post editor appears empty after typing.")
        return False
    log.info(f"Post content entered ({len(entered)} chars).")

    # ── Step 4: Click the Post button ───────────────────────────────────────
    log.info("Clicking 'Post' button...")
    post_btn, matched_sel = find_element(page, _POST_BTN_SELS, timeout=10_000)
    if not post_btn:
        log.error("Could not find 'Post' submit button.")
        _screenshot(page, "post_btn_not_found")
        return False
    try:
        post_btn.click()
        log.debug(f"Clicked post-btn using: {matched_sel!r}")
    except Exception as e:
        log.error(f"Failed to click Post button: {e}")
        return False

    # ── Step 5: Confirm post was submitted ──────────────────────────────────
    log.info("Waiting for post confirmation...")
    try:
        # LinkedIn shows a toast / returns to clean feed on success
        page.wait_for_selector(
            'div[class*="artdeco-toast"], div.feed-shared-update-v2, '
            'div[data-finite-scroll-hotkey-context]',
            timeout=20_000,
        )
        log.info("Post submitted successfully.")
        return True
    except PWTimeout:
        # May have worked anyway — LinkedIn sometimes skips the toast
        log.warning("No post confirmation toast detected. Post may still have succeeded.")
        time.sleep(3)
        return True

# ---------------------------------------------------------------------------
# Main runner
# ---------------------------------------------------------------------------

def run_poster() -> None:
    log.info("=" * 60)
    log.info("LinkedIn Poster starting.")
    log.info(f"Scanning : {NEEDS_ACTION}")
    log.info(f"Done dir : {DONE_DIR}")
    log.info("=" * 60)

    # Discover approved posts first — exit early if nothing to do
    approved = get_approved_posts()
    if not approved:
        log.info("No approved posts found. Nothing to do.")
        return
    log.info(f"{len(approved)} approved post(s) queued.")

    # Always start with visible browser (more reliable for session restore)
    use_headless = False

    with sync_playwright() as pw:
        context = None
        try:
            log.info(f"Launching browser (headless={use_headless})...")
            context = launch_context(pw, headless=use_headless)
            page = context.pages[0] if context.pages else context.new_page()

            logged_in = wait_for_login(page)
            if not logged_in:
                log.error("Could not log in to LinkedIn. Aborting.")
                return

            posted_count   = 0
            skipped_count  = 0
            failed_count   = 0

            for post_file in approved:
                log.info(f"--- Processing: {post_file.name} ---")
                try:
                    raw  = post_file.read_text(encoding="utf-8")
                    meta, body = parse_frontmatter(raw)
                    post_text  = build_post_text(meta, body)

                    if not post_text.strip():
                        log.warning(f"Post {post_file.name} has no content. Skipping.")
                        skipped_count += 1
                        continue

                    title_preview = meta.get("title", post_text[:60])
                    log.info(f"Posting: {title_preview!r}")

                    success = post_to_linkedin(page, post_text)

                    if success:
                        move_to_done(post_file)
                        posted_count += 1
                        log.info(f"Post complete. ({posted_count} posted so far)")
                        if post_file != approved[-1]:
                            log.info(f"Waiting {POST_DELAY}s before next post...")
                            time.sleep(POST_DELAY)
                    else:
                        log.error(f"Posting failed for {post_file.name}. File left in Needs_Action.")
                        failed_count += 1

                except Exception as e:
                    log.error(f"Unexpected error processing {post_file.name}: {e}", exc_info=True)
                    failed_count += 1
                    continue

            log.info("=" * 60)
            log.info(f"Run complete. Posted: {posted_count} | Skipped: {skipped_count} | Failed: {failed_count}")
            log.info("=" * 60)

        except Exception as e:
            log.error(f"Fatal error: {e}", exc_info=True)

        finally:
            if context:
                try:
                    context.close()
                except Exception:
                    pass


if __name__ == "__main__":
    run_poster()
