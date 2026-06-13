"""Network condition simulation helpers using Playwright CDP."""
from playwright.sync_api import Page

from configs import settings
from utils.logger import get_logger

log = get_logger(__name__)


def _cdp_session(page: Page):
    """Return a CDP session for the given page (Chromium only)."""
    return page.context.new_cdp_session(page)


def throttle(page: Page, profile: dict) -> None:
    """Apply a network throttle profile to the page via CDP.

    Profile keys: offline, downloadThroughput, uploadThroughput, latency
    Use the preset dicts in configs.settings (NETWORK_SLOW_3G etc.).
    """
    try:
        cdp = _cdp_session(page)
        cdp.send("Network.enable")
        cdp.send("Network.emulateNetworkConditions", profile)
        log.info("[Network] Throttled: download=%s KB/s latency=%s ms",
                 profile.get("downloadThroughput", 0) // 1000,
                 profile.get("latency", 0))
    except Exception as exc:
        log.warning("[Network] Could not apply throttle: %s", exc)


def reset(page: Page) -> None:
    """Remove any network throttling from the page."""
    throttle(page, {
        "offline": False,
        "downloadThroughput": -1,
        "uploadThroughput": -1,
        "latency": 0,
    })
    log.info("[Network] Reset to full speed")


def set_slow_3g(page: Page) -> None:
    throttle(page, settings.NETWORK_SLOW_3G)


def set_fast_3g(page: Page) -> None:
    throttle(page, settings.NETWORK_FAST_3G)


def set_offline(page: Page) -> None:
    throttle(page, settings.NETWORK_OFFLINE)


def wait_for_page_load(page: Page, timeout: int = None) -> bool:
    """Wait for network idle after a throttle test; return True if loaded."""
    from configs.settings import TIMEOUT_LONG
    timeout = timeout or TIMEOUT_LONG
    try:
        page.wait_for_load_state("networkidle", timeout=timeout)
        return True
    except Exception:
        return False


def detect_loader(page: Page) -> bool:
    """Return True if a loading spinner/skeleton is visible on the page."""
    selectors = [
        "[class*='loader' i]",
        "[class*='spinner' i]",
        "[class*='skeleton' i]",
        "[class*='loading' i]",
        "[aria-busy='true']",
    ]
    for sel in selectors:
        try:
            if page.locator(sel).first.is_visible(timeout=1000):
                return True
        except Exception:
            pass
    return False


def detect_app_error(page: Page) -> bool:
    """Return True if an application error or crash screen is visible."""
    error_indicators = [
        "Application Error",
        "Something went wrong",
        "An error occurred",
        "500",
        "503",
        "502",
    ]
    for text in error_indicators:
        try:
            if page.get_by_text(text, exact=False).count() > 0:
                return True
        except Exception:
            pass
    return False
