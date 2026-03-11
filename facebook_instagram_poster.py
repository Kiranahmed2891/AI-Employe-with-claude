"""
facebook_instagram_poster.py
Posts approved SOCIAL_*.md files to Facebook Page and/or Instagram.

Human-in-the-Loop: only posts files where frontmatter status is 'approved'.
After posting, moves file to Done/SOCIAL_posted_{timestamp}.md.

Frontmatter fields:
  type      — facebook | instagram | both
  hashtags  — appended at end of post
  image_url — required for Instagram; optional for Facebook
  status    — pending (skip) | approved (post)

Post body: everything after the closing --- delimiter.
Config:    social_config.env in the same directory.
"""

import logging
import os
import re
import time
from datetime import datetime
from pathlib import Path

import requests

# ---------------------------------------------------------------------------
# Load social_config.env
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).parent.resolve()
ENV_FILE = BASE_DIR / "social_config.env"


def _load_env(path: Path) -> None:
    if not path.exists():
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key   = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


_load_env(ENV_FILE)

FB_ACCESS_TOKEN = os.environ.get("FB_ACCESS_TOKEN", "")
FB_PAGE_ID      = os.environ.get("FB_PAGE_ID", "")
IG_USER_ID      = os.environ.get("IG_USER_ID", "")

GRAPH_VERSION = "v19.0"
GRAPH_BASE    = f"https://graph.facebook.com/{GRAPH_VERSION}"

# ---------------------------------------------------------------------------
# Directory setup
# ---------------------------------------------------------------------------

NEEDS_ACTION = BASE_DIR / "Needs_Action"
DONE_DIR     = BASE_DIR / "Done"
LOGS_DIR     = BASE_DIR / "Logs"

for _d in [NEEDS_ACTION, DONE_DIR, LOGS_DIR]:
    _d.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

log_file = LOGS_DIR / f"social_poster_{datetime.now().strftime('%Y-%m-%d')}.log"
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
# Frontmatter parser
# ---------------------------------------------------------------------------


def parse_post_file(raw: str) -> tuple:
    """Returns (frontmatter_dict, body_text)."""
    parts = re.split(r"^---\s*$", raw, maxsplit=2, flags=re.MULTILINE)
    if len(parts) < 3:
        return {}, raw.strip()

    fm = {}
    for line in parts[1].splitlines():
        m = re.match(r'^(\w+):\s*"?(.+?)"?\s*$', line)
        if m:
            fm[m.group(1).lower()] = m.group(2).strip()

    return fm, parts[2].strip()


# ---------------------------------------------------------------------------
# Facebook Graph API
# ---------------------------------------------------------------------------


def _check_fb_config() -> None:
    if not FB_ACCESS_TOKEN or FB_ACCESS_TOKEN.startswith("your_"):
        raise ValueError("FB_ACCESS_TOKEN not configured in social_config.env")
    if not FB_PAGE_ID or FB_PAGE_ID.startswith("your_"):
        raise ValueError("FB_PAGE_ID not configured in social_config.env")


def post_to_facebook(message: str, image_url: str = "") -> str:
    """
    Post text (and optional image) to a Facebook Page.
    Returns the new post ID on success, raises RuntimeError on API error.
    """
    _check_fb_config()

    if image_url:
        url  = f"{GRAPH_BASE}/{FB_PAGE_ID}/photos"
        data = {
            "caption":      message,
            "url":          image_url,
            "access_token": FB_ACCESS_TOKEN,
        }
    else:
        url  = f"{GRAPH_BASE}/{FB_PAGE_ID}/feed"
        data = {
            "message":      message,
            "access_token": FB_ACCESS_TOKEN,
        }

    resp   = requests.post(url, data=data, timeout=30)
    result = resp.json()

    if "error" in result:
        err = result["error"]
        raise RuntimeError(
            f"Facebook API error {err.get('code', '?')}: {err.get('message', result)}"
        )

    return result.get("id", "unknown")


# ---------------------------------------------------------------------------
# Instagram Graph API (two-step)
# ---------------------------------------------------------------------------


def _check_ig_config() -> None:
    if not FB_ACCESS_TOKEN or FB_ACCESS_TOKEN.startswith("your_"):
        raise ValueError("FB_ACCESS_TOKEN not configured in social_config.env")
    if not IG_USER_ID or IG_USER_ID.startswith("your_"):
        raise ValueError("IG_USER_ID not configured in social_config.env")


def post_to_instagram(caption: str, image_url: str) -> str:
    """
    Publish a photo post to Instagram Business account.
    Step 1: Create media container.
    Step 2: Publish container.
    Returns the published media ID on success, raises RuntimeError on failure.
    """
    _check_ig_config()

    if not image_url:
        raise ValueError(
            "Instagram requires image_url. "
            "Host your image online (HTTPS) and add its URL to the post frontmatter."
        )

    # Step 1 — create media container
    container_url  = f"{GRAPH_BASE}/{IG_USER_ID}/media"
    container_data = {
        "caption":      caption,
        "image_url":    image_url,
        "access_token": FB_ACCESS_TOKEN,
    }

    cr = requests.post(container_url, data=container_data, timeout=30)
    cr_json = cr.json()

    if "error" in cr_json:
        err = cr_json["error"]
        raise RuntimeError(
            f"Instagram container error {err.get('code', '?')}: {err.get('message', cr_json)}"
        )

    creation_id = cr_json.get("id")
    if not creation_id:
        raise RuntimeError(f"Instagram container returned no ID. Response: {cr_json}")

    log.info(f"  Instagram container created: {creation_id}")
    time.sleep(3)  # Let Meta process the image before publishing

    # Step 2 — publish
    publish_url  = f"{GRAPH_BASE}/{IG_USER_ID}/media_publish"
    publish_data = {
        "creation_id":  creation_id,
        "access_token": FB_ACCESS_TOKEN,
    }

    pr      = requests.post(publish_url, data=publish_data, timeout=30)
    pr_json = pr.json()

    if "error" in pr_json:
        err = pr_json["error"]
        raise RuntimeError(
            f"Instagram publish error {err.get('code', '?')}: {err.get('message', pr_json)}"
        )

    return pr_json.get("id", "unknown")


# ---------------------------------------------------------------------------
# Process a single post file
# ---------------------------------------------------------------------------


def process_post(file_path: Path) -> None:
    log.info(f"Processing: {file_path.name}")

    try:
        raw = file_path.read_text(encoding="utf-8")
    except Exception as e:
        log.error(f"  Cannot read file: {e}")
        return

    fm, body = parse_post_file(raw)

    # Gate on approval
    status = fm.get("status", "pending").strip().lower()
    if status != "approved":
        log.info(f"  Skipped — status is '{status}' (requires 'approved')")
        return

    post_type = fm.get("type", "").strip().lower()
    hashtags  = fm.get("hashtags", "").strip()
    image_url = fm.get("image_url", "").strip()

    if not post_type:
        log.warning(f"  Skipped — 'type' field missing (use: facebook, instagram, or both)")
        return

    if not body:
        log.warning(f"  Skipped — post body is empty (write content after the --- delimiter)")
        return

    # Build full message
    full_message = f"{body}\n\n{hashtags}" if hashtags else body

    results    = []
    any_posted = False

    # ---- Facebook ----
    if post_type in ("facebook", "both"):
        try:
            post_id = post_to_facebook(full_message, image_url)
            log.info(f"  Facebook: posted. ID: {post_id}")
            results.append(f"facebook_post_id: {post_id}")
            any_posted = True
        except Exception as e:
            log.error(f"  Facebook: FAILED — {e}")
            results.append(f"facebook_error: {e}")

    # ---- Instagram ----
    if post_type in ("instagram", "both"):
        if not image_url:
            log.warning(
                "  Instagram: SKIPPED — image_url is required for Instagram. "
                "Add a publicly accessible HTTPS image URL to the frontmatter."
            )
            results.append("instagram_skipped: image_url not provided")
        else:
            try:
                media_id = post_to_instagram(full_message, image_url)
                log.info(f"  Instagram: posted. Media ID: {media_id}")
                results.append(f"instagram_media_id: {media_id}")
                any_posted = True
            except Exception as e:
                log.error(f"  Instagram: FAILED — {e}")
                results.append(f"instagram_error: {e}")

    if post_type not in ("facebook", "instagram", "both"):
        log.warning(f"  Unknown type '{post_type}' — must be: facebook, instagram, or both")
        return

    # Archive to Done/ with results appended
    timestamp     = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest_name     = f"SOCIAL_posted_{timestamp}_{file_path.stem}.md"
    dest          = DONE_DIR / dest_name
    result_lines  = "\n".join(f"- {r}" for r in results)
    archived_text = f"{raw}\n\n---\n\n**Posting Results ({timestamp}):**\n{result_lines}\n"

    try:
        dest.write_text(archived_text, encoding="utf-8")
        file_path.unlink()
        outcome = "POSTED" if any_posted else "FAILED"
        log.info(f"  Archived: Done/{dest_name} [{outcome}]")
    except Exception as e:
        log.error(f"  Could not archive {file_path.name}: {e}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def debug_token() -> None:
    """Print token identity and page token info to diagnose permission errors."""
    print("\n" + "=" * 60)
    print("DEBUG — Token Diagnostics")
    print("=" * 60)

    # 1. Confirm token loaded
    token_preview = FB_ACCESS_TOKEN[:20] + "..." if len(FB_ACCESS_TOKEN) > 20 else FB_ACCESS_TOKEN
    print(f"\n[1] FB_ACCESS_TOKEN (first 20 chars): {token_preview}")
    print(f"    FB_PAGE_ID: {FB_PAGE_ID}")
    print(f"    IG_USER_ID: {IG_USER_ID}")

    # 2. /me — tells us if this is a User token or Page token
    print(f"\n[2] GET /me — token identity:")
    try:
        r = requests.get(
            f"{GRAPH_BASE}/me",
            params={"access_token": FB_ACCESS_TOKEN},
            timeout=10,
        )
        print(f"    {r.json()}")
    except Exception as e:
        print(f"    ERROR: {e}")

    # 3. /{page-id}?fields=access_token — fetch the Page's own access token
    print(f"\n[3] GET /{FB_PAGE_ID}?fields=access_token — page token lookup:")
    try:
        r = requests.get(
            f"{GRAPH_BASE}/{FB_PAGE_ID}",
            params={"fields": "access_token,name,id", "access_token": FB_ACCESS_TOKEN},
            timeout=10,
        )
        print(f"    {r.json()}")
    except Exception as e:
        print(f"    ERROR: {e}")

    print("\n" + "=" * 60 + "\n")


def main() -> None:
    log.info("=" * 60)
    log.info("Facebook / Instagram Poster starting.")
    log.info(f"Scanning: {NEEDS_ACTION}")
    log.info("=" * 60)

    debug_token()

    all_files = sorted(NEEDS_ACTION.glob("SOCIAL_*.md"))

    if not all_files:
        log.info("No SOCIAL_*.md files found in Needs_Action/. Nothing to do.")
        return

    approved = [
        f for f in all_files
        if "status: approved" in f.read_text(encoding="utf-8", errors="ignore")
    ]

    log.info(f"Found {len(all_files)} SOCIAL file(s), {len(approved)} approved.")

    if not approved:
        log.info("No approved posts. Change status to 'approved' when ready to publish.")
        return

    for file_path in approved:
        try:
            process_post(file_path)
        except Exception as e:
            log.error(
                f"Unexpected error on {file_path.name}: {e}", exc_info=True
            )

    log.info("Done.")


if __name__ == "__main__":
    main()
