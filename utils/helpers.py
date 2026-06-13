"""Reusable test-helper utilities.

Provides smart waits, retry logic, loader detection, toast validation,
and application-error detection so test files stay lean and consistent.
"""
import time
from typing import Callable, Optional

from playwright.sync_api import Page, TimeoutError as PWTimeout

from utils.logger import get_logger

log = get_logger(__name__)


# ── Retry ─────────────────────────────────────────────────────────────────────

def retry(fn: Callable, max_attempts: int = 3, delay_ms: int = 600):
    """Call fn(); on any exception re-try up to max_attempts times.

    Returns the result of fn() on success; re-raises the last exception.
    """
    last_exc: Optional[Exception] = None
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            if attempt < max_attempts:
                log.warning("Attempt %d/%d failed (%s), retrying...", attempt, max_attempts, exc)
                time.sleep(delay_ms / 1000)
    raise last_exc


# ── Loader / spinner ─────────────────────────────────────────────────────────

_LOADER_SELECTORS = [
    "[aria-busy='true']",
    "[class*='loader' i]:not([class*='preloader' i])",
    "[class*='spinner' i]",
    "[class*='skeleton' i]",
    "[class*='loading' i]",
    "[role='progressbar']",
]


def wait_for_loader_gone(page: Page, timeout: int = 10_000) -> None:
    """Block until all visible loading indicators disappear."""
    for sel in _LOADER_SELECTORS:
        loc = page.locator(f"{sel}:visible")
        if loc.count() > 0:
            try:
                loc.first.wait_for(state="hidden", timeout=timeout)
            except PWTimeout:
                log.debug("Loader '%s' still visible after %dms – continuing", sel, timeout)


# ── Smart element wait ────────────────────────────────────────────────────────

def wait_for_stable(locator, timeout: int = 5_000) -> None:
    """Wait for a locator to be visible and stop moving (animation-safe)."""
    locator.wait_for(state="visible", timeout=timeout)
    # Brief settle for CSS transitions
    locator.page.wait_for_timeout(150)


# ── Navigation wait ───────────────────────────────────────────────────────────

def wait_for_navigation(page: Page, url_pattern: str = "", timeout: int = 20_000) -> None:
    """Wait for networkidle; optionally assert URL matches pattern."""
    page.wait_for_load_state("networkidle", timeout=timeout)
    if url_pattern:
        import re
        assert re.search(url_pattern, page.url), \
            f"Expected URL matching '{url_pattern}', got '{page.url}'"


# ── Toast / success ───────────────────────────────────────────────────────────

def wait_for_toast(page: Page, keyword: str = "success", timeout: int = 8_000) -> bool:
    """Return True if a toast/alert containing keyword becomes visible."""
    import re
    checks = [
        page.get_by_role("alert").filter(has_text=re.compile(keyword, re.I)),
        page.locator(
            "[class*='mantine-Notification'], [class*='toast' i], [class*='snackbar' i]"
        ).filter(has_text=re.compile(keyword, re.I)),
        page.get_by_text(re.compile(keyword, re.I)),
    ]
    for loc in checks:
        try:
            loc.first.wait_for(state="visible", timeout=timeout)
            return True
        except PWTimeout:
            continue
    return False


# ── Application error detection ───────────────────────────────────────────────

_APP_ERROR_TEXTS = [
    "Application Error",
    "Something went wrong",
    "An error occurred",
    "Unexpected error",
    "500 Internal Server Error",
    "503 Service Unavailable",
]


def detect_app_error(page: Page) -> bool:
    """Return True if the page shows a crash/error screen."""
    for text in _APP_ERROR_TEXTS:
        try:
            if page.get_by_text(text, exact=False).count() > 0:
                log.warning("[AppError] Detected: '%s' on %s", text, page.url)
                return True
        except Exception:
            pass
    return False


# ── Console error capture ─────────────────────────────────────────────────────

def attach_console_listener(page: Page, errors: list) -> None:
    """Append any browser console errors to the given list."""

    def _on_console(msg):
        if msg.type == "error":
            errors.append(f"[console.error] {msg.text}")

    page.on("console", _on_console)


# ── Dropdown helpers ──────────────────────────────────────────────────────────

def select_from_dropdown(
    page: Page,
    trigger_locator,
    value: str,
    timeout: int = 10_000,
) -> bool:
    """Click a Mantine Select/Combobox trigger, pick value; return True on success."""
    import re
    try:
        trigger_locator.wait_for(state="visible", timeout=timeout)
        trigger_locator.hover()
        page.wait_for_timeout(200)
        trigger_locator.click()
        page.wait_for_timeout(400)

        opt = page.get_by_role("option", name=re.compile(re.escape(value), re.I))
        if opt.count() == 0:
            opt = page.locator(
                f'[class*="mantine-Select-option"]:has-text("{value}"), '
                f'[class*="mantine-Combobox-option"]:has-text("{value}"), '
                f'li:has-text("{value}")'
            )
        if opt.count() == 0:
            page.keyboard.press("Escape")
            return False
        opt.first.wait_for(state="visible", timeout=timeout)
        opt.first.hover()
        page.wait_for_timeout(150)
        opt.first.click()
        page.wait_for_timeout(200)
        log.debug("Selected '%s' from dropdown", value)
        return True
    except Exception as exc:
        log.warning("Dropdown select failed for '%s': %s", value, exc)
        try:
            page.keyboard.press("Escape")
        except Exception:
            pass
        return False
