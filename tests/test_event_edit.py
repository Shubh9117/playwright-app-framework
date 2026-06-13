"""Event Edit tests – EVT_EDT_001 to EVT_EDT_015.

Flow:
  - All tests navigate to the session-scoped shared event (from conftest).
  - No per-test event creation.
  - Tests are designed so accumulated state does not break subsequent tests:
    * Read-only / navigation tests never mutate identifying data.
    * Edit tests change fields then verify the save; subsequent tests navigate
      by URL (not name) so name changes between tests are harmless.
  - Results go to the timestamped Excel report (via `report`) and optionally to
    EventTestCases.xlsx (via `excel`).
"""
import re
import time
from datetime import datetime
from typing import Optional

import pytest
from playwright.sync_api import Page

from configs.settings import EXCEL_FILE, TIMEOUT_LONG, TIMEOUT_NETWORK
from pages.event_category_page import EventCategoryPage
from pages.event_form_page import EventFormPage
from pages.events_list_page import EventsListPage
from utils.excel_handler import ExcelHandler
from utils.helpers import wait_for_loader_gone
from utils.logger import get_logger
from utils.report_manager import ReportManager
from utils.screenshot_helper import capture_on_error

log = get_logger(__name__)

MODULE = "Event Edit"

# ── Test data ─────────────────────────────────────────────────────────────────
VALID_START_DATE  = "15/07/2025"
VALID_START_TIME  = "09:00 AM"
VALID_END_DATE    = "17/07/2025"
VALID_END_TIME    = "05:00 PM"
UPDATED_END_DATE  = "20/07/2025"
UPDATED_END_TIME  = "06:00 PM"
DEFAULT_LEVEL     = "National"
DEFAULT_MODE      = "Offline"
DEFAULT_TYPE      = "Workshop"
UPDATED_LEVEL     = "International"
UPDATED_MODE      = "Online"
UPDATED_TYPE      = "Conference"

ALL_TABS = [
    "Event Category", "Event Details", "Event Involvement",
    "Event Alignment", "Event Report",
]

TC_ROW_MAP = {f"EVT_EDT_{str(i).zfill(3)}": i + 1 for i in range(1, 16)}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _unique(base: str = "EditEvent") -> str:
    return f"{base}_{datetime.now().strftime('%m%d%H%M%S')}"


def _record(
    handler: Optional[ExcelHandler],
    rm: Optional[ReportManager],
    tc: str,
    test_name: str,
    status: str,
    err: str = "",
    exec_time: float = 0.0,
    screenshot: str = "",
) -> None:
    if handler:
        row = TC_ROW_MAP.get(tc)
        if row:
            handler.write_result("EditResults", row, status, error_message=err)
    if rm:
        rm.write(tc, MODULE, test_name, status, err, exec_time, screenshot)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def excel():
    if not EXCEL_FILE.exists():
        log.warning("Excel file not found – legacy edit results will not be written")
        yield None
        return
    yield ExcelHandler(str(EXCEL_FILE))


# ── P1 Tests ──────────────────────────────────────────────────────────────────

class TestEventEditP1:
    """EVT_EDT_001 – EVT_EDT_010 : core edit functionality and validation."""

    def test_EVT_EDT_001_open_event_via_action_button(
        self, page, shared_event, excel, report
    ):
        """Clicking the Edit/Action button on an event row should open the edit page."""
        tc, name = "EVT_EDT_001", "open_event_via_action_button"
        t0 = time.time()
        try:
            event_name = shared_event.get("name", "")
            assert event_name, "shared_event name not available"
            listing = EventsListPage(page)
            listing.navigate_to_manage_events()
            listing.search(event_name)
            page.wait_for_timeout(800)
            url = listing.open_event(event_name)
            assert "/apps/Events/" in url, f"Unexpected edit URL: {url}"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - edit page URL: %s", tc, url)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_EDT_002_all_tabs_visible_on_edit_page(
        self, page, shared_event, excel, report
    ):
        """All 5 event tabs should be visible on the edit page."""
        tc, name = "EVT_EDT_002", "all_tabs_visible_on_edit_page"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            missing = []
            for tab in ALL_TABS:
                loc = page.get_by_role("tab", name=tab, exact=True)
                if loc.count() == 0:
                    loc = page.get_by_text(tab, exact=True)
                if loc.count() == 0:
                    missing.append(tab)
            assert not missing, f"Tabs not found: {missing}"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - all 5 tabs present", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_EDT_003_navigate_to_details_tab(
        self, page, shared_event, excel, report
    ):
        """Event Details tab should display the Event Name field when clicked."""
        tc, name = "EVT_EDT_003", "navigate_to_details_tab"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            cat = EventCategoryPage(page)
            cat.go_to_details_tab()
            page.wait_for_timeout(800)
            name_field = page.get_by_label("Event Name", exact=True)
            if name_field.count() == 0:
                name_field = page.get_by_placeholder("Name of Event")
            assert name_field.count() > 0, "Event Name field not visible on Details tab"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - Details tab loaded", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_EDT_004_edit_event_name_and_save(
        self, page, shared_event, excel, report
    ):
        """Editing the event name and saving should show a success notification."""
        tc, name = "EVT_EDT_004", "edit_event_name_and_save"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            cat = EventCategoryPage(page)
            cat.go_to_details_tab()
            page.wait_for_timeout(500)
            new_name = _unique("EditedEvent")
            cat.fill_event_name(new_name)
            cat.save_event_details()
            saved = cat.verify_details_saved(timeout=10000)
            assert saved, "No success notification after editing event name"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - name updated to '%s'", tc, new_name)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_EDT_005_edit_level_and_save(
        self, page, shared_event, excel, report
    ):
        """Changing Level of Event and saving should succeed."""
        tc, name = "EVT_EDT_005", "edit_level_and_save"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            cat = EventCategoryPage(page)
            cat.go_to_details_tab()
            page.wait_for_timeout(500)
            cat.select_level(UPDATED_LEVEL)
            cat.save_event_details()
            saved = cat.verify_details_saved(timeout=10000)
            assert saved, f"No success after changing Level to '{UPDATED_LEVEL}'"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - Level changed to '%s'", tc, UPDATED_LEVEL)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_EDT_006_edit_mode_and_save(
        self, page, shared_event, excel, report
    ):
        """Changing Mode of Conduction and saving should succeed."""
        tc, name = "EVT_EDT_006", "edit_mode_and_save"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            cat = EventCategoryPage(page)
            cat.go_to_details_tab()
            page.wait_for_timeout(500)
            cat.select_mode(UPDATED_MODE)
            cat.save_event_details()
            saved = cat.verify_details_saved(timeout=10000)
            assert saved, f"No success after changing Mode to '{UPDATED_MODE}'"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - Mode changed to '%s'", tc, UPDATED_MODE)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_EDT_007_edit_type_and_save(
        self, page, shared_event, excel, report
    ):
        """Changing Type of Conduction and saving should succeed."""
        tc, name = "EVT_EDT_007", "edit_type_and_save"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            cat = EventCategoryPage(page)
            cat.go_to_details_tab()
            page.wait_for_timeout(500)
            cat.select_type(UPDATED_TYPE)
            cat.save_event_details()
            saved = cat.verify_details_saved(timeout=10000)
            assert saved, f"No success after changing Type to '{UPDATED_TYPE}'"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - Type changed to '%s'", tc, UPDATED_TYPE)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_EDT_008_edit_blank_name_validation(
        self, page, shared_event, excel, report
    ):
        """Saving with a blank Event Name should show a validation error."""
        tc, name = "EVT_EDT_008", "edit_blank_name_validation"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            cat = EventCategoryPage(page)
            cat.go_to_details_tab()
            page.wait_for_timeout(500)
            cat.fill_event_name("")
            cat.save_event_details()
            page.wait_for_timeout(1500)
            form = EventFormPage(page)
            has_error = form.has_validation_error()
            success_shown = cat.verify_save_success(timeout=3000)
            assert has_error or not success_shown, \
                "System accepted blank Event Name without validation error"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - blank name correctly rejected/flagged", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_EDT_009_success_toast_after_edit(
        self, page, shared_event, excel, report
    ):
        """A success notification/toast must appear after a valid edit save."""
        tc, name = "EVT_EDT_009", "success_toast_after_edit"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            cat = EventCategoryPage(page)
            cat.go_to_details_tab()
            page.wait_for_timeout(500)
            new_name = _unique("Toast")
            cat.fill_event_name(new_name)
            cat.save_event_details()
            saved = cat.verify_details_saved(timeout=10000)
            assert saved, "Success toast/notification did not appear after edit"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - success toast shown", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_EDT_010_edit_and_select_category(
        self, page, shared_event, excel, report
    ):
        """After editing event details, selecting a category and saving should succeed."""
        tc, name = "EVT_EDT_010", "edit_and_select_category"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            cat = EventCategoryPage(page)
            cat.go_to_details_tab()
            page.wait_for_timeout(500)
            cat.fill_event_name(_unique("CatEdit"))
            cat.save_event_details()
            cat.verify_details_saved(timeout=8000)

            cat.go_to_category_tab()
            page.wait_for_timeout(500)
            cat.expand_all_accordions()
            page.wait_for_timeout(400)
            checkboxes = page.locator('input[type="checkbox"]')
            assert checkboxes.count() > 0, "No checkboxes available on Category tab"
            if not checkboxes.first.is_checked():
                checkboxes.first.check()
                page.wait_for_timeout(300)
            cat.click_save()
            saved = cat.verify_save_success(timeout=10000)
            assert saved, "No success after saving category post-edit"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - edit + category save successful", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise


# ── P2 Tests ──────────────────────────────────────────────────────────────────

class TestEventEditP2:
    """EVT_EDT_011 – EVT_EDT_015 : dates, tab navigation, listing verification."""

    def test_EVT_EDT_011_edit_end_date_and_save(
        self, page, shared_event, excel, report
    ):
        """Updating End Date to a later date and saving should succeed."""
        tc, name = "EVT_EDT_011", "edit_end_date_and_save"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            cat = EventCategoryPage(page)
            cat.go_to_details_tab()
            page.wait_for_timeout(500)
            cat.fill_end_datetime(UPDATED_END_DATE, UPDATED_END_TIME)
            cat.save_event_details()
            saved = cat.verify_details_saved(timeout=10000)
            assert saved, f"No success after updating End Date to {UPDATED_END_DATE}"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - End Date updated to %s", tc, UPDATED_END_DATE)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_EDT_012_updated_name_visible_in_listing(
        self, page, shared_event, excel, report
    ):
        """After editing the event name, the new name should appear in the listing."""
        tc, name = "EVT_EDT_012", "updated_name_visible_in_listing"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            new_name = _unique("UpdatedListing")
            cat = EventCategoryPage(page)
            cat.go_to_details_tab()
            page.wait_for_timeout(500)
            cat.fill_event_name(new_name)
            cat.save_event_details()
            cat.verify_details_saved(timeout=10000)

            listing = EventsListPage(page)
            listing.navigate_to_manage_events()
            listing.search(new_name)
            page.wait_for_timeout(1000)
            assert listing.is_event_visible(new_name), \
                f"Updated event name '{new_name}' not visible in listing"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - updated name '%s' visible in listing", tc, new_name)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_EDT_013_navigate_to_involvement_tab(
        self, page, shared_event, excel, report
    ):
        """Event Involvement tab should be reachable from the edit page."""
        tc, name = "EVT_EDT_013", "navigate_to_involvement_tab"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            cat = EventCategoryPage(page)
            cat.click_tab("Event Involvement")
            page.wait_for_timeout(800)
            assert "/apps/Events/" in page.url, "Navigated away from event page"
            assert page.get_by_text("Event Involvement", exact=False).count() > 0, \
                "Involvement tab content not visible"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - Involvement tab opened", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_EDT_014_navigate_to_alignment_tab(
        self, page, shared_event, excel, report
    ):
        """Event Alignment tab should be reachable from the edit page."""
        tc, name = "EVT_EDT_014", "navigate_to_alignment_tab"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            cat = EventCategoryPage(page)
            cat.click_tab("Event Alignment")
            page.wait_for_timeout(800)
            assert "/apps/Events/" in page.url, "Navigated away from event page"
            assert page.get_by_text("Event Alignment", exact=False).count() > 0, \
                "Alignment tab content not visible"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - Alignment tab opened", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_EDT_015_navigate_to_report_tab(
        self, page, shared_event, excel, report
    ):
        """Event Report tab should be reachable from the edit page."""
        tc, name = "EVT_EDT_015", "navigate_to_report_tab"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            cat = EventCategoryPage(page)
            cat.click_tab("Event Report")
            page.wait_for_timeout(800)
            assert "/apps/Events/" in page.url, "Navigated away from event page"
            assert page.get_by_text("Event Report", exact=False).count() > 0, \
                "Report tab content not visible"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - Report tab opened", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise
