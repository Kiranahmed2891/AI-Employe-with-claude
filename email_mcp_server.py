"""
email_mcp_server.py
MCP server exposing email tools for the AI Employee Vault.

SAFETY RULE: send_email NEVER sends email directly.
It creates Pending_Approval/SEND_EMAIL_{timestamp}.md for human review.
A human must move the file to Approved/ before email_approval_watcher.py sends it.

Tools:
  send_email(to, subject, body, cc="")  → creates approval file in Pending_Approval/
  draft_email(to, subject, body)         → saves draft to Needs_Action/
  list_drafts()                          → returns all EMAIL_DRAFT_*.md files

Run via MCP client (e.g. Claude Desktop):
  See README_EMAIL_MCP.txt for configuration steps.
"""

import re
import logging
from datetime import datetime
from pathlib import Path

from mcp.server.fastmcp import FastMCP

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR     = Path(__file__).parent.resolve()
PENDING_DIR  = BASE_DIR / "Pending_Approval"
NEEDS_ACTION = BASE_DIR / "Needs_Action"
LOGS_DIR     = BASE_DIR / "Logs"

for d in [PENDING_DIR, NEEDS_ACTION, LOGS_DIR]:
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
    ],
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# MCP Server
# ---------------------------------------------------------------------------

mcp = FastMCP("AI Employee Email Server")


def _esc(value: str) -> str:
    """Wrap a value in YAML-safe double quotes."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


# ---------------------------------------------------------------------------
# Tool: send_email
# ---------------------------------------------------------------------------

@mcp.tool()
def send_email(to: str, subject: str, body: str, cc: str = "") -> str:
    """
    Request to send an email. NEVER sends directly.
    Creates a Pending_Approval/SEND_EMAIL_{timestamp}.md file for human review.
    A human must move the file to Approved/ before it is actually sent
    by email_approval_watcher.py.

    Args:
        to:      Recipient email address (required)
        subject: Email subject line (required)
        body:    Email body as plain text (required)
        cc:      Optional CC email address (leave empty if not needed)

    Returns:
        Confirmation message with the approval file path and next steps.
    """
    cc_val   = cc.strip() if cc else ""
    created  = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename  = PENDING_DIR / f"SEND_EMAIL_{timestamp}.md"

    content = (
        "---\n"
        f"to: {_esc(to.strip())}\n"
        f"subject: {_esc(subject.strip())}\n"
        f"cc: {_esc(cc_val)}\n"
        f"created: {_esc(created)}\n"
        "status: pending\n"
        "---\n\n"
        f"**To:** {to.strip()}  \n"
        f"**Subject:** {subject.strip()}  \n"
        f"**CC:** {cc_val if cc_val else '(none)'}  \n"
        f"**Created:** {created}  \n\n"
        "---\n\n"
        "**Email Body:**\n\n"
        f"{body.strip()}\n\n"
        "---\n\n"
        "_This file is awaiting human approval._  \n"
        "_Move to Approved/ to send, or Rejected/ to discard._\n"
    )

    try:
        filename.write_text(content, encoding="utf-8")
        log.info(f"Approval file created: {filename.name} | To: {to} | Subject: {subject}")
        return (
            f"APPROVAL FILE CREATED — email NOT yet sent.\n"
            f"File: {filename}\n\n"
            f"Next steps:\n"
            f"  1. Review: {filename}\n"
            f"  2. Move to Approved/ when ready to send\n"
            f"  3. email_approval_watcher.py will detect it and send automatically\n\n"
            f"To discard: Move to {BASE_DIR / 'Rejected'}"
        )
    except Exception as e:
        log.error(f"Failed to create approval file: {e}")
        return f"ERROR: Could not create approval file: {e}"


# ---------------------------------------------------------------------------
# Tool: draft_email
# ---------------------------------------------------------------------------

@mcp.tool()
def draft_email(to: str, subject: str, body: str) -> str:
    """
    Save an email draft to Needs_Action/ for later review.
    Does NOT send the email and does NOT create an approval file.
    Use this to save email ideas you want to refine before requesting approval.

    Args:
        to:      Recipient email address
        subject: Email subject line
        body:    Email body as plain text

    Returns:
        Confirmation message with the draft file path.
    """
    created   = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename  = NEEDS_ACTION / f"EMAIL_DRAFT_{timestamp}.md"

    content = (
        "---\n"
        "type: email_draft\n"
        f"to: {_esc(to.strip())}\n"
        f"subject: {_esc(subject.strip())}\n"
        f"created: {_esc(created)}\n"
        "status: draft\n"
        "---\n\n"
        f"**To:** {to.strip()}  \n"
        f"**Subject:** {subject.strip()}  \n"
        f"**Created:** {created}  \n\n"
        "---\n\n"
        "**Draft Body:**\n\n"
        f"{body.strip()}\n"
    )

    try:
        filename.write_text(content, encoding="utf-8")
        log.info(f"Draft saved: {filename.name} | To: {to} | Subject: {subject}")
        return (
            f"DRAFT SAVED: {filename}\n\n"
            f"To request sending, use the send_email tool with this content,\n"
            f"or manually create a SEND_EMAIL_*.md file in Pending_Approval/."
        )
    except Exception as e:
        log.error(f"Failed to save draft: {e}")
        return f"ERROR: Could not save draft: {e}"


# ---------------------------------------------------------------------------
# Tool: list_drafts
# ---------------------------------------------------------------------------

@mcp.tool()
def list_drafts() -> str:
    """
    List all email drafts saved in Needs_Action/.

    Returns:
        A formatted list of all EMAIL_DRAFT_*.md files with to/subject/created info.
    """
    drafts = sorted(NEEDS_ACTION.glob("EMAIL_DRAFT_*.md"))

    if not drafts:
        return "No email drafts found in Needs_Action/."

    lines = [f"Found {len(drafts)} draft(s):\n"]
    for draft_path in drafts:
        try:
            raw = draft_path.read_text(encoding="utf-8")
            to_m      = re.search(r'^to:\s*"?([^"\n]+)"?', raw, re.MULTILINE)
            subject_m = re.search(r'^subject:\s*"?([^"\n]+)"?', raw, re.MULTILINE)
            created_m = re.search(r'^created:\s*"?([^"\n]+)"?', raw, re.MULTILINE)
            to_val      = to_m.group(1).strip('"')      if to_m      else "unknown"
            subject_val = subject_m.group(1).strip('"') if subject_m else "unknown"
            created_val = created_m.group(1).strip('"') if created_m else "unknown"
            lines.append(f"  {draft_path.name}")
            lines.append(f"    To:      {to_val}")
            lines.append(f"    Subject: {subject_val}")
            lines.append(f"    Created: {created_val}")
            lines.append("")
        except Exception as e:
            lines.append(f"  {draft_path.name} — could not read: {e}")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run()
