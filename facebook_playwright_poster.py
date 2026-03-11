"""
facebook_playwright_poster.py
Posts approved SOCIAL_*.md files to a Facebook Page using Playwright.

No Meta API review required — uses real browser automation.
Session saved to facebook_session/ (first run = visible login, then headless).

Human-in-the-Loop: ONLY posts files where frontmatter  status: approved

Frontmatter:
  type      — facebook | both  (instagram-only files are skipped here)
  hashtags  — appended at end of post
  image_url — optional; URL is added to post text so Facebook auto-embeds it
  status    — approved (post) | pending (skip)

Facebook Page: https://www.facebook.com/4361913690734376
"""

import logging
import re
import shutil
import time
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR      = Path(__file__).parent.resolve()
SESSION_DIR   = BASE_DIR / "facebook_session"
SESSION_FILE  = BASE_DIR / "facebook_session.json"   # explicit storage_state save
NEEDS_ACTION  = BASE_DIR / "Needs_Action"
DONE_DIR      = BASE_DIR / "Done"
LOGS_DIR      = BASE_DIR / "Logs"

FB_PAGE_ID    = "61588614404685"
FB_HOME_URL   = "https://web.facebook.com/"
FB_PAGE_URL   = "https://web.facebook.com/profile.php?id=61588614404685"
FB_LOGIN_URL  = "https://web.facebook.com/login"

POST_DELAY   = 3    # seconds between UI actions
INTER_DELAY  = 10   # seconds between consecutive posts

for _d in [SESSION_DIR, NEEDS_ACTION, DONE_DIR, LOGS_DIR]:
    _d.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Selectors  (multiple fallbacks — Facebook DOM changes frequently)
# ---------------------------------------------------------------------------

# Logged-in indicator
SEL_LOGGED_IN = (
    'div[data-pagelet="LeftRail"], '
    '[aria-label="Facebook"][role="navigation"], '
    'div[data-pagelet="MWHome"], '
    '[aria-label="Your profile"]'
)

# Login page indicator
SEL_LOGIN_PAGE = 'input[name="email"], form[action*="/login"]'

# "Create post" trigger — exact attempts in order, screenshot saved on each failure
_COMPOSER_ATTEMPTS = [
    ("1_aria_placeholder",   lambda p: p.locator('[aria-placeholder*="your mind"]').first),
    ("2_role_btn_text",      lambda p: p.locator('div[role="button"]:has-text("What\'s on your mind?")').first),
    ("3_get_by_role_name",   lambda p: p.get_by_role("button", name="What's on your mind?").first),
    ("4_span_text",          lambda p: p.locator('span:has-text("What\'s on your mind?")').first),
    ("5_aria_label_mind",    lambda p: p.locator('[aria-label*="your mind"]').first),
]

# Text editor inside the Create post modal — scoped to the dialog
_EDITOR_SELS = [
    'div[role="dialog"] [data-lexical-editor="true"]',
    'div[role="dialog"] div[contenteditable="true"]',
    '[data-lexical-editor="true"][aria-placeholder*="mind"]',
    '[data-lexical-editor="true"][aria-label*="mind"]',
    'div[role="dialog"] div[role="textbox"]',
]


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

_log_file = LOGS_DIR / f"facebook_poster_{datetime.now().strftime('%Y-%m-%d')}.log"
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
# Frontmatter parser
# ---------------------------------------------------------------------------

def parse_frontmatter(raw: str) -> tuple:
    """Returns (metadata_dict, body_text). No external YAML dependency."""
    if not raw.lstrip().startswith("---"):
        return {}, raw.strip()

    parts = re.split(r"^---\s*$", raw, maxsplit=2, flags=re.MULTILINE)
    if len(parts) < 3:
        return {}, raw.strip()

    meta: dict = {}
    current_key = None
    buf = []

    def _flush():
        if current_key is not None:
            meta[current_key] = " ".join(buf).strip().strip("\"'")

    for line in parts[1].splitlines():
        m = re.match(r'^(\w[\w\-]*)\s*:\s*(.*)', line)
        if m:
            _flush()
            buf = []
            current_key = m.group(1).lower()
            v = m.group(2).strip()
            if v:
                buf = [v]
        elif current_key and line.startswith("  "):
            buf.append(line.strip())

    _flush()
    return meta, parts[2].strip()

# ---------------------------------------------------------------------------
# Session helpers
# ---------------------------------------------------------------------------

def session_exists() -> bool:
    """True when facebook_session/ contains a real Chromium profile."""
    if not SESSION_DIR.exists():
        return False
    return sum(1 for _ in SESSION_DIR.rglob("*")) > 30

# ---------------------------------------------------------------------------
# Browser launch
# ---------------------------------------------------------------------------

def launch_context(pw, headless: bool):
    return pw.chromium.launch_persistent_context(
        user_data_dir=str(SESSION_DIR),
        headless=headless,
        slow_mo=80,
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

# ---------------------------------------------------------------------------
# Screenshot helper
# ---------------------------------------------------------------------------

def _screenshot(page, label: str) -> None:
    try:
        dest = LOGS_DIR / f"fb_debug_{label}.png"
        page.screenshot(path=str(dest))
        log.info(f"Screenshot: {dest.name}")
    except Exception as e:
        log.debug(f"Screenshot failed ({label}): {e}")

# ---------------------------------------------------------------------------
# Login helpers
# ---------------------------------------------------------------------------

def is_logged_in(page) -> bool:
    url = page.url.lower()
    if any(x in url for x in ("/login", "/checkpoint", "/recover", "login?next=")):
        return False
    try:
        page.wait_for_selector(SEL_LOGGED_IN, timeout=5_000)
        return True
    except PWTimeout:
        return "facebook.com" in url and "login" not in url


def wait_for_login(page, ctx) -> None:
    log.info("=" * 50)
    log.info("FACEBOOK LOGIN REQUIRED.")
    log.info("1. Enter your Facebook email and password in the browser.")
    log.info("2. Complete any 2FA / CAPTCHA if prompted.")
    log.info("3. Once the news feed loads, the script continues automatically.")
    log.info("=" * 50)

    # Wait for URL to leave the login page (up to 60s for user to type credentials)
    try:
        page.wait_for_url("**/facebook.com/**", timeout=60_000)
    except PWTimeout:
        pass

    # Poll until logged-in UI is visible
    while True:
        try:
            page.wait_for_selector(SEL_LOGGED_IN, timeout=5_000)
            if is_logged_in(page):
                # Explicitly save session cookies + storage to JSON
                ctx.storage_state(path=str(SESSION_FILE))
                log.info(f"Login confirmed. Session saved to {SESSION_FILE.name}")
                return
        except PWTimeout:
            pass
        time.sleep(2)

# ---------------------------------------------------------------------------
# Dismiss login overlay popup (shown on Page URLs when FB shows "See more" gate)
# ---------------------------------------------------------------------------

def _dismiss_login_overlay(page) -> None:
    """
    Facebook sometimes shows a 'See more from [Page]' login modal over the Page.
    Click the X / close button to dismiss it so the composer is accessible.
    """
    _CLOSE_SELS = [
        'div[aria-label="Close"][role="button"]',
        'button[aria-label="Close"]',
        '[data-testid="dialog_title_close_button"]',
        'div[role="button"][aria-label*="Close"]',
        'div[role="dialog"] div[aria-label="Close"]',
    ]
    for sel in _CLOSE_SELS:
        try:
            btn = page.locator(sel).first
            btn.wait_for(state="visible", timeout=3_000)
            btn.click()
            log.info(f"Dismissed login overlay via: {sel}")
            page.wait_for_timeout(1500)
            return
        except Exception:
            continue
    log.info("No login overlay found — proceeding.")


# ---------------------------------------------------------------------------
# Switch into Page mode
# ---------------------------------------------------------------------------

def _switch_to_page(page) -> None:
    """
    When viewing a Page as a personal profile, Facebook shows a
    'Switch into [Page]'s Page to start managing it' banner with a 'Switch Now' button.
    Click it to enter Page mode so the post composer becomes available.
    """
    _SWITCH_SELS = [
        'div[aria-label="Switch Now"]',
        'div[role="button"]:has-text("Switch Now")',
        'button:has-text("Switch Now")',
        'div[role="button"]:has-text("Switch")',
    ]
    for sel in _SWITCH_SELS:
        try:
            btn = page.locator(sel).first
            btn.wait_for(state="visible", timeout=3_000)
            btn.click()
            log.info(f"Switched into Page mode via: {sel}")
            page.wait_for_load_state("domcontentloaded", timeout=15_000)
            try:
                page.wait_for_load_state("networkidle", timeout=10_000)
            except PWTimeout:
                pass
            page.wait_for_timeout(2000)
            _screenshot(page, "01b_after_switch")
            return
        except Exception:
            continue
    log.info("No 'Switch Now' banner found — already in Page mode or not needed.")


# ---------------------------------------------------------------------------
# Post to Facebook Page
# ---------------------------------------------------------------------------

def post_to_facebook_page(page, message: str) -> None:
    """Navigate to the Facebook Page and publish a post. Raises on any failure."""

    log.info(f"Navigating to Page: {FB_PAGE_URL}")
    page.goto(FB_PAGE_URL, timeout=60_000)
    page.wait_for_load_state("domcontentloaded", timeout=30_000)
    try:
        page.wait_for_load_state("networkidle", timeout=15_000)
    except PWTimeout:
        log.warning("networkidle timeout — continuing with domcontentloaded.")
    page.wait_for_timeout(3000)
    _screenshot(page, "01_page_loaded")

    # Guard: if we landed on a login page the session has expired
    if not is_logged_in(page):
        _screenshot(page, "01_session_expired")
        raise RuntimeError(
            "Session expired or not logged in. "
            "Delete the facebook_session/ folder and re-run to log in again."
        )

    # Dismiss any "See more from [Page]" login overlay
    _dismiss_login_overlay(page)

    # Switch into Page mode if Facebook shows the "Switch Now" banner
    _switch_to_page(page)

    # --- Step 1: Open the composer (each failed attempt saves its own screenshot) ---
    clicked = False
    for name, get_el in _COMPOSER_ATTEMPTS:
        try:
            el = get_el(page)
            el.wait_for(state="visible", timeout=4_000)
            el.scroll_into_view_if_needed()
            time.sleep(0.5)
            el.click()
            clicked = True
            log.info(f"Composer trigger: {name}")
            break
        except Exception as exc:
            log.warning(f"Attempt {name} failed: {exc}")
            _screenshot(page, f"attempt_{name}")

    if not clicked:
        raise RuntimeError(
            "Could not find 'Create post' button after all 5 attempts. "
            "Check Logs/fb_debug_attempt_*.png to see what Facebook is showing."
        )

    time.sleep(POST_DELAY)
    _screenshot(page, "02_composer_opened")

    # --- Step 1b: Ensure audience is set to Public ---
    _AUDIENCE_SELS = [
        'div[role="dialog"] div[aria-label="Public"]',
        'div[role="dialog"] div[role="button"]:has-text("Public")',
        'div[role="dialog"] [aria-label*="audience"]',
    ]
    audience_confirmed = False
    for sel in _AUDIENCE_SELS:
        try:
            el = page.locator(sel).first
            el.wait_for(state="visible", timeout=3_000)
            label = el.inner_text().strip()
            log.info(f"Audience selector found: '{label}' via {sel}")
            if "public" not in label.lower():
                el.click()
                time.sleep(1)
                # Pick "Public" from the dropdown
                pub = page.locator('[role="menuitem"]:has-text("Public"), [role="option"]:has-text("Public")').first
                try:
                    pub.wait_for(state="visible", timeout=3_000)
                    pub.click()
                    log.info("Audience set to Public.")
                    time.sleep(1)
                except Exception:
                    page.keyboard.press("Escape")
                    log.warning("Could not select Public from dropdown — leaving as-is.")
            else:
                log.info("Audience already Public — no change needed.")
            audience_confirmed = True
            break
        except Exception:
            continue
    if not audience_confirmed:
        log.info("Audience selector not found — assuming default (Public).")

    # --- Step 2: Find text editor ---
    editor = None
    editor_sel = None
    for sel in _EDITOR_SELS:
        try:
            el = page.locator(sel).first
            el.wait_for(state="visible", timeout=4_000)
            editor = el
            editor_sel = sel
            log.info(f"Editor: {sel}")
            break
        except Exception:
            continue

    if editor is None:
        _screenshot(page, "03_editor_not_found")
        raise RuntimeError(
            "Could not find post text editor. "
            "See Logs/fb_debug_02_composer_opened.png."
        )

    # --- Step 3: Type content ---
    editor.click()
    time.sleep(0.8)

    # Use keyboard.type for Lexical/React editors — fill() often fails
    page.keyboard.type(message, delay=18)

    time.sleep(POST_DELAY)
    _screenshot(page, "03_text_entered")

    # Dismiss hashtag/mention autocomplete dropdown (ONE Escape only — two closes the whole dialog)
    page.keyboard.press("Escape")
    time.sleep(2)

    # Verify text actually appeared (Lexical sometimes needs a nudge)
    try:
        visible_text = editor.inner_text().strip()
    except Exception:
        visible_text = ""  # editor reference stale if dialog was closed accidentally

    if not visible_text:
        log.warning("Text may not have entered correctly — retrying with press_sequentially...")
        editor.click()
        page.keyboard.select_all()
        page.keyboard.press("Delete")
        time.sleep(0.5)
        editor.press_sequentially(message, delay=20)
        time.sleep(POST_DELAY)
        page.keyboard.press("Escape")
        time.sleep(2)
        _screenshot(page, "03b_text_retry")

    # --- Step 4: Click Post / Next button ---
    # Facebook Pages use a two-step flow: type → "Next" → final "Post" button.
    # Try "Post" first (exact), then fall back to "Next".
    _FIRST_BTN_ORDER = [
        ("text_is_Post",   lambda p: p.locator('div[role="dialog"] [role="button"]:text-is("Post")').last),
        ("aria_label_Post",lambda p: p.locator('div[role="dialog"] [aria-label="Post"][role="button"]').last),
        ("text_is_Next",   lambda p: p.locator('div[role="dialog"] [role="button"]:text-is("Next")').last),
        ("aria_label_Next",lambda p: p.locator('div[role="dialog"] [aria-label="Next"][role="button"]').last),
    ]

    _screenshot(page, "before_post_click")
    log.info("Pre-submit state captured. Proceeding to click Post/Next.")

    posted = False
    clicked_next = False
    for name, get_btn in _FIRST_BTN_ORDER:
        try:
            btn = get_btn(page)
            btn.wait_for(state="visible", timeout=5_000)
            btn.scroll_into_view_if_needed()
            time.sleep(0.3)
            btn.click()
            log.info(f"Button clicked: {name}")
            if "Next" in name:
                clicked_next = True
            else:
                posted = True
            break
        except Exception as exc:
            log.warning(f"Button attempt {name} failed: {exc}")
            continue

    # Two-step flow: after "Next", wait for and click the final Post button
    if clicked_next:
        time.sleep(3)
        _screenshot(page, "after_next_click")
        _FINAL_BTN_ORDER = [
            ("text_is_Post",    lambda p: p.locator('div[role="dialog"] [role="button"]:text-is("Post")').last),
            ("text_is_Publish", lambda p: p.locator('div[role="dialog"] [role="button"]:text-is("Publish")').last),
            ("aria_label_Post", lambda p: p.locator('div[role="dialog"] [aria-label="Post"][role="button"]').last),
        ]
        for name, get_btn in _FINAL_BTN_ORDER:
            try:
                btn = get_btn(page)
                btn.wait_for(state="visible", timeout=5_000)
                btn.scroll_into_view_if_needed()
                time.sleep(0.3)
                btn.click()
                log.info(f"Final post button clicked: {name}")
                posted = True
                break
            except Exception as exc:
                log.warning(f"Final button attempt {name} failed: {exc}")
                continue

    if not posted:
        _screenshot(page, "04_post_btn_not_found")
        raise RuntimeError(
            "Could not find Post button. "
            "See Logs/fb_debug_before_post_click.png."
        )

    # Wait 5s, check URL, screenshot
    time.sleep(5)
    log.info(f"Post-submit URL: {page.url}")
    _screenshot(page, "after_post_click")

    try:
        page.wait_for_selector('div[role="dialog"]', state="hidden", timeout=8_000)
        log.info("Compose dialog closed — post submitted.")
    except PWTimeout:
        log.warning("Compose dialog still open after click — post may not have submitted.")
        _screenshot(page, "after_post_dialog_check")

    # Dismiss any promo dialog (WhatsApp button, boosting prompts, etc.)
    _PROMO_SELS = [
        'div[role="dialog"] div[role="button"]:text-is("Not now")',
        'div[role="dialog"] div[aria-label="Not now"]',
        'div[role="dialog"] div[role="button"]:has-text("Not now")',
        'div[role="dialog"] div[role="button"]:has-text("Skip")',
    ]
    for sel in _PROMO_SELS:
        try:
            btn = page.locator(sel).first
            btn.wait_for(state="visible", timeout=3_000)
            btn.click()
            log.info(f"Dismissed promo dialog via: {sel}")
            time.sleep(1)
            break
        except Exception:
            continue
    else:
        # Try Escape as last resort
        try:
            page.keyboard.press("Escape")
        except Exception:
            pass

    # Navigate back to Page feed and verify post is visible
    time.sleep(2)
    page.goto(FB_PAGE_URL, timeout=60_000)
    page.wait_for_load_state("domcontentloaded", timeout=30_000)
    try:
        page.wait_for_load_state("networkidle", timeout=10_000)
    except PWTimeout:
        pass
    time.sleep(3)
    _screenshot(page, "final")

# ---------------------------------------------------------------------------
# Process one SOCIAL_*.md file
# ---------------------------------------------------------------------------

def process_post(page, file_path: Path) -> bool:
    log.info(f"Processing: {file_path.name}")

    try:
        raw = file_path.read_text(encoding="utf-8")
    except Exception as e:
        log.error(f"  Cannot read file: {e}")
        return False

    meta, body = parse_frontmatter(raw)

    status = meta.get("status", "pending").strip().lower()
    if status != "approved":
        log.info(f"  Skipped — status: '{status}' (needs 'approved')")
        return False

    post_type = meta.get("type", "").strip().lower()
    if post_type not in ("facebook", "both"):
        log.info(f"  Skipped — type: '{post_type}' (this script handles 'facebook' and 'both')")
        return False

    if not body:
        log.warning("  Skipped — post body is empty")
        return False

    hashtags  = meta.get("hashtags", "").strip().strip("\"'")
    image_url = meta.get("image_url", "").strip()

    # Build full message: body + optional image URL + hashtags
    parts = [body]
    if image_url:
        parts.append(image_url)   # Facebook auto-embeds as a link preview
    if hashtags:
        parts.append(hashtags)
    full_message = "\n\n".join(p for p in parts if p)

    try:
        post_to_facebook_page(page, full_message)
    except Exception as e:
        log.error(f"  Post FAILED: {e}")
        return False

    # Archive to Done/
    ts        = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest_name = f"SOCIAL_posted_fb_{ts}_{file_path.stem}.md"
    dest      = DONE_DIR / dest_name
    try:
        result_note = f"\n\n---\n\n**Posted to Facebook Page {FB_PAGE_ID}:** {ts}\n"
        dest.write_text(raw + result_note, encoding="utf-8")
        file_path.unlink()
        log.info(f"  Archived: Done/{dest_name}")
    except Exception as e:
        log.error(f"  Archive failed: {e}")

    return True

# ---------------------------------------------------------------------------
# Get approved posts
# ---------------------------------------------------------------------------

def get_approved_posts() -> list:
    approved = []
    for path in sorted(NEEDS_ACTION.glob("SOCIAL_*.md")):
        try:
            raw  = path.read_text(encoding="utf-8")
            meta, _ = parse_frontmatter(raw)
            status   = meta.get("status", "").lower()
            if status == "approved":
                approved.append(path)
                log.info(f"Approved: {path.name}")
            else:
                log.info(f"Skipping {path.name} (status: {status!r})")
        except Exception as e:
            log.error(f"Could not read {path.name}: {e}")
    return approved

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    log.info("=" * 60)
    log.info("Facebook Playwright Poster starting.")
    log.info(f"Page  : {FB_PAGE_URL}")
    log.info(f"Session: {SESSION_DIR}")
    log.info("=" * 60)

    approved = get_approved_posts()
    if not approved:
        log.info("No approved SOCIAL_*.md posts found. Nothing to do.")
        return

    log.info(f"{len(approved)} approved post(s) to publish.")

    use_headless = session_exists()
    if use_headless:
        log.info("Existing session found — starting headless.")
    else:
        log.info("No session found — browser will open for manual login.")

    with sync_playwright() as pw:
        ctx = launch_context(pw, headless=use_headless)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()

        try:
            log.info("Loading Facebook...")
            page.goto(FB_HOME_URL, timeout=60_000)
            page.wait_for_load_state("domcontentloaded", timeout=30_000)
            time.sleep(2)

            # Check URL directly — most reliable signal for expired/missing session
            if "login" in page.url.lower() or not is_logged_in(page):
                if use_headless:
                    log.warning("Session invalid (URL contains 'login'). Clearing session and restarting visible.")
                    ctx.close()
                    shutil.rmtree(SESSION_DIR, ignore_errors=True)
                    SESSION_DIR.mkdir()
                    if SESSION_FILE.exists():
                        SESSION_FILE.unlink()
                    ctx  = launch_context(pw, headless=False)
                    page = ctx.pages[0] if ctx.pages else ctx.new_page()
                    page.goto(FB_LOGIN_URL, timeout=60_000)

                wait_for_login(page, ctx)

            time.sleep(2)
            _screenshot(page, "00_logged_in")
            log.info("Logged in to Facebook.")

            for file_path in approved:
                try:
                    success = process_post(page, file_path)
                    if success:
                        time.sleep(INTER_DELAY)
                except Exception as e:
                    log.error(f"Unexpected error on {file_path.name}: {e}", exc_info=True)

        finally:
            ctx.close()

    log.info("Done.")


if __name__ == "__main__":
    main()
