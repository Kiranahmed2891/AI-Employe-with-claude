"""
instagram_playwright_poster.py
Posts approved SOCIAL_*.md files (type: instagram or type: both) to Instagram.

Feed post  — requires image_url in frontmatter; downloads and uploads the image.
Story post — no image_url; generates a branded image from the post text using Pillow.

Session: instagram_session/ (separate from facebook_session/).
First run: browser opens visibly — click "Log in with Facebook" to authenticate.
Subsequent runs: headless using saved session.

Human-in-the-Loop: ONLY posts files where frontmatter  status: approved
"""

import logging
import re
import tempfile
import time
import urllib.request
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR      = Path(__file__).parent.resolve()
SESSION_FILE  = BASE_DIR / "instagram_session.json"   # storage_state JSON
NEEDS_ACTION  = BASE_DIR / "Needs_Action"
DONE_DIR      = BASE_DIR / "Done"
LOGS_DIR      = BASE_DIR / "Logs"

IG_URL        = "https://www.instagram.com/"
IG_LOGIN_URL  = "https://www.instagram.com/accounts/login/"

POST_DELAY    = 3    # seconds between UI actions
INTER_DELAY   = 15   # seconds between consecutive posts

for _d in [NEEDS_ACTION, DONE_DIR, LOGS_DIR]:
    _d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

_log_file = LOGS_DIR / f"instagram_poster_{datetime.now().strftime('%Y-%m-%d')}.log"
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
    meta = {}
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
# Session / browser helpers
# ---------------------------------------------------------------------------

def session_exists() -> bool:
    """True if instagram_session.json exists and is non-empty."""
    return SESSION_FILE.exists() and SESSION_FILE.stat().st_size > 100


def launch_browser(pw):
    """Launch a visible Chromium browser (always headless=False for reliability)."""
    return pw.chromium.launch(
        headless=False,
        slow_mo=80,
        args=[
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-blink-features=AutomationControlled",
            "--disable-infobars",
        ],
    )


def new_context(browser):
    """Create a browser context, loading session from JSON if available."""
    kwargs = dict(
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        viewport={"width": 1440, "height": 900},
        locale="en-US",
    )
    if session_exists():
        kwargs["storage_state"] = str(SESSION_FILE)
        log.info(f"Loading saved session from {SESSION_FILE.name}")
    else:
        log.info("No saved session — fresh browser context.")
    return browser.new_context(**kwargs)

# ---------------------------------------------------------------------------
# Screenshot helper
# ---------------------------------------------------------------------------

def _screenshot(page, label: str) -> None:
    try:
        dest = LOGS_DIR / f"ig_debug_{label}.png"
        page.screenshot(path=str(dest))
        log.info(f"Screenshot: {dest.name}")
    except Exception as e:
        log.debug(f"Screenshot failed ({label}): {e}")

# ---------------------------------------------------------------------------
# Login helpers
# ---------------------------------------------------------------------------

SEL_IG_LOGGED_IN = (
    'a[href="/direct/inbox/"], '
    'svg[aria-label="Home"], '
    'svg[aria-label="New post"], '
    '[aria-label="New post"]'
)


def is_ig_logged_in(page) -> bool:
    """Logged in = URL has instagram.com and does NOT contain accounts/login."""
    url = page.url.lower()
    if "instagram.com" not in url:
        return False
    return "accounts/login" not in url


def wait_for_ig_login(page, ctx) -> None:
    print("============================================")
    print("BROWSER IS OPEN - Login to Instagram now!")
    print("Press ENTER here when you are logged in...")
    print("============================================")
    input()

    # Save session after user confirms login
    try:
        ctx.storage_state(path=str(SESSION_FILE))
        print("Session saved successfully!")
        log.info(f"Session saved → {SESSION_FILE.name}")
    except Exception as e:
        log.error(f"Could not save session: {e}")

# ---------------------------------------------------------------------------
# Dismiss popups (notifications, save-login, add-to-home-screen, etc.)
# ---------------------------------------------------------------------------

def _dismiss_popups(page) -> None:
    _SELS = [
        'button:has-text("Not Now")',
        'button:has-text("Not now")',
        '[role="button"]:has-text("Not Now")',
        'button:has-text("Cancel")',
        'button:has-text("Skip")',
        'button:has-text("Close")',
    ]
    for sel in _SELS:
        try:
            btn = page.locator(sel).first
            btn.wait_for(state="visible", timeout=1_500)
            btn.click()
            log.info(f"Dismissed popup: {sel}")
            time.sleep(0.5)
        except Exception:
            continue

# ---------------------------------------------------------------------------
# Image helpers
# ---------------------------------------------------------------------------

def download_image(url: str, dest: Path) -> bool:
    """Download image from URL to local file. Returns True on success."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            dest.write_bytes(resp.read())
        log.info(f"Downloaded image → {dest.name}")
        return True
    except Exception as e:
        log.error(f"Image download failed ({url}): {e}")
        return False


def _make_story_image(text: str, out_path: Path) -> None:
    """
    Generate a 1080×1920 JPEG branded background image with the post text.
    Used for text-only Instagram Stories (no image_url provided).
    Requires: pip install Pillow
    """
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        raise RuntimeError(
            "Pillow is required for text-only Story posts.\n"
            "Install it:  pip install Pillow"
        )

    W, H        = 1080, 1920
    BG_COLOR    = (18, 18, 35)      # dark navy
    TEXT_COLOR  = (240, 240, 240)   # near-white
    ACCENT      = (100, 180, 255)   # light blue

    img  = Image.new("RGB", (W, H), BG_COLOR)
    draw = ImageDraw.Draw(img)

    # Gradient strip at top and bottom for visual interest
    for i in range(200):
        alpha = int(80 * (1 - i / 200))
        draw.line([(0, i), (W, i)],             fill=(100, 100, 200, alpha))
        draw.line([(0, H - i), (W, H - i)],     fill=(100, 100, 200, alpha))

    # Load font
    FONT_SIZE = 58
    font = None
    for fname in ["arial.ttf", "Arial.ttf", "DejaVuSans.ttf",
                  "LiberationSans-Regular.ttf", "Helvetica.ttf"]:
        try:
            font = ImageFont.truetype(fname, FONT_SIZE)
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()

    try:
        small_font = ImageFont.truetype(
            font.path if hasattr(font, "path") else "arial.ttf", 30)
    except Exception:
        small_font = font

    # Word-wrap text
    MAX_W  = W - 160
    words  = text.split()
    lines  = []
    line   = ""
    for word in words:
        candidate = (line + " " + word).strip()
        try:
            bbox = draw.textbbox((0, 0), candidate, font=font)
            w    = bbox[2] - bbox[0]
        except Exception:
            w = len(candidate) * 32
        if w <= MAX_W:
            line = candidate
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)

    # Draw centered text block
    LINE_H   = FONT_SIZE + 22
    total_h  = len(lines) * LINE_H
    y        = (H - total_h) // 2
    for ln in lines:
        try:
            bbox = draw.textbbox((0, 0), ln, font=font)
            x    = (W - (bbox[2] - bbox[0])) // 2
        except Exception:
            x    = 80
        draw.text((x, y), ln, font=font, fill=TEXT_COLOR)
        y += LINE_H

    # Watermark
    draw.text((60, H - 90), "AI Employee Services", font=small_font, fill=ACCENT)

    img.save(str(out_path), "JPEG", quality=95)
    log.info(f"Story image generated: {out_path.name}  ({W}×{H})")

# ---------------------------------------------------------------------------
# Post to Instagram Feed (image required)
# ---------------------------------------------------------------------------

def post_feed(page, caption: str, image_path: Path) -> None:
    """Upload an image + caption to Instagram feed. Raises on failure."""
    log.info("Starting Instagram feed post…")

    # --- 1. Click "New post" / Create button ---
    _CREATE_SELS = [
        'svg[aria-label="New post"]',
        '[aria-label="New post"]',
        'svg[aria-label="Create"]',
        '[aria-label="Create"]',
        'a[href="/create/style/"]',
    ]
    create_clicked = False
    for sel in _CREATE_SELS:
        try:
            el = page.locator(sel).first
            el.wait_for(state="visible", timeout=4_000)
            try:
                el.click()
            except Exception:
                # SVGs need parent click
                page.locator(sel).locator("..").first.click()
            log.info(f"Create button: {sel}")
            create_clicked = True
            break
        except Exception:
            continue

    if not create_clicked:
        _screenshot(page, "feed_01_create_not_found")
        raise RuntimeError(
            "Could not find Instagram 'New post' Create button. "
            "See ig_debug_feed_01_create_not_found.png."
        )

    time.sleep(2)

    # If a dropdown appeared (Create → Post), click "Post"
    for menu_sel in [
        '[role="menuitem"]:has-text("Post")',
        'div[role="button"]:text-is("Post")',
        'span:text-is("Post")',
    ]:
        try:
            el = page.locator(menu_sel).first
            el.wait_for(state="visible", timeout=2_000)
            el.click()
            log.info(f"Post menu option: {menu_sel}")
            break
        except Exception:
            continue

    time.sleep(2)
    _screenshot(page, "feed_01_create_dialog")

    # --- 2. Upload image via file chooser ---
    _SELECT_SELS = [
        'button:has-text("Select from computer")',
        'div[role="button"]:has-text("Select from computer")',
        'button:has-text("Select From Computer")',
    ]

    file_uploaded = False
    for sel in _SELECT_SELS:
        try:
            with page.expect_file_chooser(timeout=5_000) as fc_info:
                page.locator(sel).first.click()
            fc_info.value.set_files(str(image_path))
            log.info(f"Image uploaded via: {sel}")
            file_uploaded = True
            break
        except Exception as e:
            log.warning(f"File chooser ({sel}): {e}")
            continue

    if not file_uploaded:
        # Last resort: hidden file input
        try:
            with page.expect_file_chooser(timeout=5_000) as fc_info:
                page.locator('input[type="file"]').first.click()
            fc_info.value.set_files(str(image_path))
            file_uploaded = True
            log.info("Image uploaded via hidden input.")
        except Exception as e:
            _screenshot(page, "feed_02_upload_failed")
            raise RuntimeError(f"Could not upload image: {e}")

    time.sleep(POST_DELAY)
    _screenshot(page, "feed_02_image_selected")

    # --- 3. Click "Next" through crop / filter steps (max 3 times) ---
    for step in range(3):
        try:
            btn = page.locator(
                'button:has-text("Next"), div[role="button"]:has-text("Next")'
            ).last
            btn.wait_for(state="visible", timeout=5_000)
            btn.click()
            log.info(f"Next (step {step + 1})")
            time.sleep(2)
        except Exception:
            break

    _screenshot(page, "feed_03_caption_step")

    # --- 4. Type caption ---
    _CAPTION_SELS = [
        'textarea[aria-label="Write a caption..."]',
        'div[aria-label="Write a caption..."][contenteditable]',
        'div[contenteditable="true"][aria-label*="caption"]',
        'textarea[placeholder*="caption"]',
        'div[role="textbox"]',
    ]
    caption_entered = False
    for sel in _CAPTION_SELS:
        try:
            el = page.locator(sel).first
            el.wait_for(state="visible", timeout=4_000)
            el.click()
            time.sleep(0.5)
            page.keyboard.type(caption, delay=15)
            log.info(f"Caption entered via: {sel}")
            caption_entered = True
            break
        except Exception:
            continue

    if not caption_entered:
        log.warning("Caption field not found — post will have no caption.")

    time.sleep(2)
    page.keyboard.press("Escape")   # close hashtag autocomplete
    time.sleep(1)
    _screenshot(page, "feed_04_caption_entered")

    # --- 5. Click Share ---
    _SHARE_SELS = [
        'div[role="button"]:text-is("Share")',
        'button:text-is("Share")',
        'div[role="button"]:has-text("Share")',
        'button:has-text("Share")',
    ]
    shared = False
    for sel in _SHARE_SELS:
        try:
            btn = page.locator(sel).last
            btn.wait_for(state="visible", timeout=5_000)
            btn.scroll_into_view_if_needed()
            btn.click()
            log.info(f"Share button: {sel}")
            shared = True
            break
        except Exception:
            continue

    if not shared:
        _screenshot(page, "feed_05_share_not_found")
        raise RuntimeError(
            "Could not find Share button. "
            "See ig_debug_feed_04_caption_entered.png."
        )

    time.sleep(POST_DELAY)
    _screenshot(page, "feed_05_shared")

    # Wait for post confirmation
    try:
        page.wait_for_selector(
            'span:has-text("Your post has been shared"), '
            'div:has-text("Post shared")',
            timeout=15_000,
        )
        log.info("Post shared confirmation received.")
    except PWTimeout:
        log.info("No confirmation element — assuming shared (dialog closed).")

    time.sleep(3)
    _screenshot(page, "feed_06_confirmed")

# ---------------------------------------------------------------------------
# Post to Instagram Stories (generated image from text)
# ---------------------------------------------------------------------------

def post_story(page, caption: str, image_path: Path) -> None:
    """Upload a generated image to Instagram Stories. Raises on failure."""
    log.info("Starting Instagram Story post…")

    # Navigate to Stories creation URL directly
    page.goto("https://www.instagram.com/stories/create/", timeout=30_000)
    page.wait_for_load_state("domcontentloaded", timeout=20_000)
    time.sleep(2)
    _screenshot(page, "story_01_create_page")

    # If the URL redirected away, fall back to clicking "New story" buttons
    if "stories/create" not in page.url:
        log.info("Direct URL didn't work — trying New story button…")
        _STORY_SELS = [
            '[aria-label="New story"]',
            'svg[aria-label="New story"]',
            'button:has-text("Your story")',
            '[role="button"]:has-text("New story")',
        ]
        for sel in _STORY_SELS:
            try:
                el = page.locator(sel).first
                el.wait_for(state="visible", timeout=3_000)
                el.click()
                log.info(f"Story button: {sel}")
                time.sleep(2)
                break
            except Exception:
                continue

    _screenshot(page, "story_01b_after_nav")

    # Upload the generated image
    _UPLOAD_SELS = [
        'button:has-text("Select from computer")',
        'div[role="button"]:has-text("Select from computer")',
        'input[type="file"]',
    ]
    file_uploaded = False
    for sel in _UPLOAD_SELS:
        try:
            if "input" in sel:
                page.locator(sel).first.set_input_files(str(image_path))
                file_uploaded = True
                log.info("Story image set via file input.")
            else:
                with page.expect_file_chooser(timeout=5_000) as fc_info:
                    page.locator(sel).first.click()
                fc_info.value.set_files(str(image_path))
                file_uploaded = True
                log.info(f"Story image uploaded via: {sel}")
            break
        except Exception as e:
            log.warning(f"Story upload ({sel}): {e}")
            continue

    if not file_uploaded:
        _screenshot(page, "story_02_upload_failed")
        raise RuntimeError(
            "Could not upload story image. "
            "See ig_debug_story_01b_after_nav.png."
        )

    time.sleep(POST_DELAY)
    _screenshot(page, "story_02_image_uploaded")

    # Click "Your story" to publish
    _PUBLISH_SELS = [
        'button:has-text("Your story")',
        'div[role="button"]:has-text("Your story")',
        'button:text-is("Share")',
        'div[role="button"]:text-is("Share")',
    ]
    published = False
    for sel in _PUBLISH_SELS:
        try:
            btn = page.locator(sel).first
            btn.wait_for(state="visible", timeout=5_000)
            btn.click()
            log.info(f"Story publish button: {sel}")
            published = True
            break
        except Exception:
            continue

    if not published:
        _screenshot(page, "story_03_publish_not_found")
        raise RuntimeError(
            "Could not find Story publish button. "
            "See ig_debug_story_02_image_uploaded.png."
        )

    time.sleep(POST_DELAY + 2)
    _screenshot(page, "story_03_published")
    log.info("Story posted.")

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
    if post_type not in ("instagram", "both"):
        log.info(f"  Skipped — type: '{post_type}' (handles 'instagram' and 'both')")
        return False

    if not body:
        log.warning("  Skipped — post body is empty")
        return False

    hashtags  = meta.get("hashtags", "").strip().strip("\"'")
    image_url = meta.get("image_url", "").strip()
    caption   = f"{body}\n\n{hashtags}" if hashtags else body

    # Navigate to IG home to get a clean state
    page.goto(IG_URL, timeout=60_000)
    page.wait_for_load_state("domcontentloaded", timeout=30_000)
    try:
        page.wait_for_load_state("networkidle", timeout=10_000)
    except PWTimeout:
        pass
    time.sleep(2)
    _dismiss_popups(page)
    _screenshot(page, "home_before_post")

    success = False

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)

        if image_url:
            # Feed post — download the image then upload
            img_file = tmp_path / "post_image.jpg"
            if not download_image(image_url, img_file):
                log.error(f"  Cannot download image — skipping.")
                return False
            try:
                post_feed(page, caption, img_file)
                success = True
            except Exception as e:
                log.error(f"  Feed post FAILED: {e}")
                return False
        else:
            # Text-only → generate Story image
            log.info("  No image_url — posting as Story with generated image.")
            story_img = tmp_path / "story_image.jpg"
            try:
                _make_story_image(caption, story_img)
            except Exception as e:
                log.error(f"  Story image generation failed: {e}")
                return False
            try:
                post_story(page, caption, story_img)
                success = True
            except Exception as e:
                log.error(f"  Story post FAILED: {e}")
                return False

    if not success:
        return False

    # Archive to Done/
    ts        = datetime.now().strftime("%Y%m%d_%H%M%S")
    post_kind = "feed" if image_url else "story"
    dest_name = f"SOCIAL_posted_ig_{post_kind}_{ts}_{file_path.stem}.md"
    dest      = DONE_DIR / dest_name
    try:
        note = f"\n\n---\n\n**Posted to Instagram ({post_kind}):** {ts}\n"
        dest.write_text(raw + note, encoding="utf-8")
        file_path.unlink()
        log.info(f"  Archived: Done/{dest_name}")
    except Exception as e:
        log.error(f"  Archive failed: {e}")

    return True

# ---------------------------------------------------------------------------
# Scan for approved posts
# ---------------------------------------------------------------------------

def get_approved_posts() -> list:
    approved = []
    for path in sorted(NEEDS_ACTION.glob("SOCIAL_*.md")):
        try:
            raw       = path.read_text(encoding="utf-8")
            meta, _   = parse_frontmatter(raw)
            status    = meta.get("status", "").lower()
            post_type = meta.get("type", "").lower()
            if status == "approved" and post_type in ("instagram", "both"):
                approved.append(path)
                log.info(f"Approved: {path.name}  (type: {post_type})")
            else:
                log.info(f"Skipping {path.name}  (status: {status!r}, type: {post_type!r})")
        except Exception as e:
            log.error(f"Could not read {path.name}: {e}")
    return approved

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    log.info("=" * 60)
    log.info("Instagram Playwright Poster starting.")
    log.info(f"Instagram : {IG_URL}")
    log.info(f"Session   : {SESSION_FILE.name}")
    log.info("=" * 60)

    approved = get_approved_posts()
    if not approved:
        log.info("No approved SOCIAL_*.md posts (type: instagram or both) found.")
        return

    log.info(f"{len(approved)} approved post(s) to publish.")
    if session_exists():
        log.info("Saved session found — will load cookies from JSON.")
    else:
        log.info("No saved session — login required in browser window.")

    with sync_playwright() as pw:
        browser = launch_browser(pw)          # always headless=False
        ctx     = new_context(browser)        # loads session.json if present
        page    = ctx.new_page()

        try:
            log.info("Loading Instagram…")
            input("LOGIN NOW in the browser. Press ENTER here when done: ")
            page.goto(IG_URL, timeout=60_000)
            page.wait_for_load_state("domcontentloaded", timeout=30_000)
            time.sleep(2)

            if not is_ig_logged_in(page):
                log.info("Not logged in — redirecting to login page.")
                # Delete stale session file if it exists
                if SESSION_FILE.exists():
                    SESSION_FILE.unlink()
                    log.info("Deleted stale session file.")
                page.goto(IG_LOGIN_URL, timeout=60_000)
                page.wait_for_load_state("domcontentloaded", timeout=15_000)
                time.sleep(1)
                wait_for_ig_login(page, ctx)

            _dismiss_popups(page)
            time.sleep(2)
            _screenshot(page, "00_logged_in")
            log.info("Logged in to Instagram.")

            for file_path in approved:
                try:
                    success = process_post(page, file_path)
                    if success:
                        time.sleep(INTER_DELAY)
                except Exception as e:
                    log.error(
                        f"Unexpected error on {file_path.name}: {e}", exc_info=True
                    )

        finally:
            ctx.close()
            browser.close()

    log.info("Done.")


if __name__ == "__main__":
    main()
