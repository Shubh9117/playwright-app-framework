"""Automatic screenshot capture on failure, organised by test name."""
import re
from datetime import datetime
from pathlib import Path

from playwright.sync_api import Page

from configs.settings import SCREENSHOTS_DIR
from utils.logger import get_logger

log = get_logger(__name__)

SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)


def capture(page: Page, tc_id: str, reason: str = "") -> str:
    """Save a screenshot to screenshots/failures/<tc_id>_<reason>_<ts>.png.

    Returns the file path as a string.
    """
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe = re.sub(r"[^\w]", "_", reason[:50]) if reason else "failure"
    filename = f"{tc_id}_{safe}_{ts}.png"
    path = SCREENSHOTS_DIR / filename
    try:
        page.screenshot(path=str(path), full_page=True)
        log.info("[Screenshot] Saved: %s", path)
    except Exception as exc:
        log.warning("[Screenshot] Could not save screenshot: %s", exc)
    return str(path)


def capture_on_error(page: Page, tc_id: str, exc: Exception) -> str:
    """Convenience wrapper: capture screenshot from an exception."""
    return capture(page, tc_id, str(exc))
