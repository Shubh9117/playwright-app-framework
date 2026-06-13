"""pytest configuration and shared fixtures.

KEY DESIGN PRINCIPLES:
  1. Login once per session  – auth state saved to auth/auth_state.json.
  2. Create ONE shared event per session – reused by all detail/category/edit tests.
  3. Dynamic Excel report   – new timestamped .xlsx file created each run.
  4. Per-test page fixture  – fresh browser context per test (no cross-test pollution).
  5. Auto-screenshot        – any failing test captures a screenshot automatically.
  6. Browser runs maximized – no_viewport=True so the OS window drives the viewport.
"""
import base64
import json
import time
from datetime import datetime
from pathlib import Path

import pytest
from playwright.sync_api import Browser, Page, Playwright, sync_playwright

from browser_setup import launch_browser
from configs import settings
from pages.event_form_page import EventFormPage
from pages.events_list_page import EventsListPage
from pages.login_page import LoginPage
from utils.logger import get_logger
from utils.report_manager import ReportManager

log = get_logger("conftest")


def _auth_state_is_valid(auth_file: Path, min_ttl_seconds: int = 3600) -> bool:
    """Return True only if the saved auth state has tokens valid for >= min_ttl_seconds.

    Checks both the custom app JWT and the Firebase access token expiry.
    Firebase refresh tokens rotate on each use, so a stale auth_state.json
    from a previous session will be rejected even if the clock expiry looks OK.
    We therefore treat anything older than min_ttl_seconds as stale.
    """
    try:
        data = json.loads(auth_file.read_text(encoding="utf-8"))
        now = time.time()
        for origin in data.get("origins", []):
            for item in origin.get("localStorage", []):
                # Custom app JWT stored as a plain token string
                if item["name"] == "token":
                    parts = item["value"].split(".")
                    if len(parts) == 3:
                        padding = len(parts[1]) % 4
                        padded = parts[1] + "=" * (4 - padding if padding else 0)
                        payload = json.loads(base64.b64decode(padded))
                        exp = payload.get("exp", 0)
                        if exp - now < min_ttl_seconds:
                            log.info("[Auth] App JWT expires in %.0fs – forcing re-login", exp - now)
                            return False
                # Firebase access token stored in stsTokenManager
                if "firebase:authUser" in item["name"]:
                    fb = json.loads(item["value"])
                    exp_ms = fb.get("stsTokenManager", {}).get("expirationTime", 0)
                    if (exp_ms / 1000) - now < min_ttl_seconds:
                        log.info("[Auth] Firebase token expires in %.0fs – forcing re-login",
                                 exp_ms / 1000 - now)
                        return False
        return True
    except Exception as exc:
        log.warning("[Auth] Could not validate auth state (%s) – forcing re-login", exc)
        return False

# Ensure runtime directories exist
for _d in [settings.AUTH_DIR, settings.SCREENSHOTS_DIR, settings.REPORTS_DIR,
           settings.TEST_DATA_DIR]:
    _d.mkdir(parents=True, exist_ok=True)

# ── Default event creation data ───────────────────────────────────────────────
_EVT_START_DATE = "15/07/2025"
_EVT_START_TIME = "09:00 AM"
_EVT_END_DATE   = "17/07/2025"
_EVT_END_TIME   = "05:00 PM"
_EVT_LEVEL      = "National"
_EVT_MODE       = "Offline"
_EVT_TYPE       = "Conference"


# ── CLI options ───────────────────────────────────────────────────────────────

def pytest_addoption(parser) -> None:
    parser.addoption("--headed",  action="store_true", default=True,
                     help="Run browser in headed mode.")
    parser.addoption("--slow-mo", action="store", type=int, default=50,
                     help="Playwright slow_mo in milliseconds.")
    parser.addoption("--relogin", action="store_true", default=False,
                     help="Force fresh login ignoring cached auth_state.json.")


# ── Playwright / Browser (session-scoped) ─────────────────────────────────────

@pytest.fixture(scope="session")
def playwright_instance():
    pw = sync_playwright().start()
    yield pw
    pw.stop()


@pytest.fixture(scope="session")
def browser(playwright_instance, request) -> Browser:
    headless = not request.config.getoption("--headed")
    slow_mo  = request.config.getoption("--slow-mo")
    b = launch_browser(
        browser_type=playwright_instance.chromium,
        headless=headless,
        slow_mo=slow_mo,
        args=settings.BROWSER_ARGS,
    )
    yield b
    b.close()


# ── One-time login → auth state ───────────────────────────────────────────────

@pytest.fixture(scope="session")
def auth_state(browser: Browser, request) -> str:
    """Login ONCE, save storage state; reused for every test.

    Re-login when:
      - --relogin flag is passed
      - auth_state.json doesn't exist
      - tokens in the saved state expire within 1 hour (Firebase tokens rotate
        on each use, so a stale file from a prior session will be rejected)
    """
    auth_file = settings.AUTH_STATE
    force     = request.config.getoption("--relogin")

    if not force and auth_file.exists() and _auth_state_is_valid(auth_file):
        log.info("[Auth] Reusing saved auth state from %s", auth_file)
        return str(auth_file)

    log.info("[Auth] Performing fresh login as %s ...", settings.USERNAME)
    ctx  = browser.new_context(no_viewport=True)
    page = ctx.new_page()
    try:
        LoginPage(page).login(settings.USERNAME, settings.PASSWORD, settings.LOGIN_URL)
        ctx.storage_state(path=str(auth_file))
        log.info("[Auth] Saved auth state -> %s", auth_file)
    finally:
        page.close()
        ctx.close()

    return str(auth_file)


# ── Session-scoped Excel report ───────────────────────────────────────────────

@pytest.fixture(scope="session")
def report() -> ReportManager:
    """Create one timestamped Excel report file per session."""
    rm = ReportManager(settings.REPORTS_DIR)
    yield rm
    rm.save()
    log.info("[Report] Final save -> %s", rm.filepath)


# ── Session-scoped shared event ───────────────────────────────────────────────

@pytest.fixture(scope="session")
def shared_event(browser: Browser, auth_state: str) -> dict:
    """Create ONE event for the whole session; yield {"name": ..., "url": ...}.

    All detail / category / edit tests navigate to this URL rather than
    creating their own events.
    """
    ctx = browser.new_context(
        storage_state=auth_state,
        no_viewport=True,
    )
    pg = ctx.new_page()
    try:
        listing = EventsListPage(pg)
        form    = EventFormPage(pg)

        listing.navigate_to_manage_events()
        listing.click_add_new_event()

        name = f"SessionEvent_{datetime.now().strftime('%m%d%H%M%S')}"
        form.fill_event_name(name)
        form.fill_start_datetime(_EVT_START_DATE, _EVT_START_TIME)
        form.fill_end_datetime(_EVT_END_DATE, _EVT_END_TIME)
        form.select_level(_EVT_LEVEL)
        form.select_mode(_EVT_MODE)
        form.select_type(_EVT_TYPE)
        form.click_save()
        form.wait_for_modal_close(timeout=15000)
        pg.wait_for_timeout(1500)

        from pages.events_list_page import _is_detail_url
        current_url = pg.url
        if _is_detail_url(current_url):
            edit_url = current_url
            log.info("[SharedEvent] Post-save redirect -> %s", edit_url)
        else:
            listing.search(name)
            pg.wait_for_timeout(1000)
            edit_url = listing.open_event(name)

        log.info("[SharedEvent] Created '%s' -> %s", name, edit_url)
        yield {"name": name, "url": edit_url}
    except Exception as exc:
        log.error("[SharedEvent] Creation failed: %s", exc)
        yield {"name": "", "url": ""}
    finally:
        pg.close()
        ctx.close()


# ── Per-test authenticated page ───────────────────────────────────────────────

@pytest.fixture
def page(browser: Browser, auth_state: str) -> Page:
    """Fresh authenticated page for every test."""
    ctx = browser.new_context(
        storage_state=auth_state,
        no_viewport=True,
    )
    pg = ctx.new_page()
    yield pg
    ctx.close()


# ── Auto-screenshot on failure ────────────────────────────────────────────────

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep     = outcome.get_result()
    if rep.when == "call" and rep.failed:
        pg = item.funcargs.get("page")
        if pg:
            from utils.screenshot_helper import capture
            name = item.name.replace("::", "_").replace(" ", "_")[:60]
            capture(pg, name, "auto_failure")
