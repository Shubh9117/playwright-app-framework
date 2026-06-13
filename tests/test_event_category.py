"""Event Category tests – EVT_CAT_001 to EVT_CAT_015.

Flow:
  - All tests navigate to the session-scoped shared event (from conftest).
  - No per-test event creation; the shared event is reused across all 15 tests.
  - Results go to the timestamped Excel report (via `report`) and optionally to
    EventTestCases.xlsx (via `excel`).
"""
import re
import time
from typing import Optional

import pytest
from playwright.sync_api import Page

from configs.settings import EXCEL_FILE, TIMEOUT_LONG
from pages.event_category_page import EventCategoryPage
from utils.excel_handler import ExcelHandler
from utils.logger import get_logger
from utils.report_manager import ReportManager
from utils.screenshot_helper import capture_on_error

log = get_logger(__name__)

MODULE = "Event Category"

TC_ROW_MAP = {f"EVT_CAT_{str(i).zfill(3)}": i + 1 for i in range(1, 16)}


# ── Helpers ───────────────────────────────────────────────────────────────────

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
            handler.write_result("CategoryResults", row, status, error_message=err)
    if rm:
        rm.write(tc, MODULE, test_name, status, err, exec_time, screenshot)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def excel():
    if not EXCEL_FILE.exists():
        log.warning("Excel file not found – legacy category results will not be written")
        yield None
        return
    yield ExcelHandler(str(EXCEL_FILE))


@pytest.fixture
def cat(page: Page, shared_event: dict) -> EventCategoryPage:
    """Fresh page pre-navigated to Event Category tab of shared event."""
    url = shared_event.get("url", "")
    assert url, "shared_event URL is empty; check that event creation succeeded"
    page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
    c = EventCategoryPage(page)
    c.go_to_category_tab()
    return c


# ── P1 Tests ──────────────────────────────────────────────────────────────────

class TestEventCategoryP1:
    """EVT_CAT_001 – EVT_CAT_010 : core Category tab functionality."""

    def test_EVT_CAT_001_category_tab_visible(self, page, shared_event, excel, report):
        tc, name = "EVT_CAT_001", "category_tab_visible"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            tab = page.get_by_role("tab", name="Event Category", exact=True)
            if tab.count() == 0:
                tab = page.get_by_text("Event Category", exact=True)
            assert tab.count() > 0, "Event Category tab not found on edit page"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - Category tab visible", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_CAT_002_accordion_sections_visible(self, page, cat, excel, report):
        tc, name = "EVT_CAT_002", "accordion_sections_visible"
        t0 = time.time()
        try:
            accordions = page.locator("button[aria-expanded]")
            assert accordions.count() > 0, "No accordion sections found on Category tab"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - %d accordion(s) visible", tc, accordions.count())
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_CAT_003_expand_first_accordion(self, page, cat, excel, report):
        tc, name = "EVT_CAT_003", "expand_first_accordion"
        t0 = time.time()
        try:
            collapsed = page.locator('button[aria-expanded="false"]').first
            if collapsed.is_visible(timeout=3000):
                label = (collapsed.text_content() or "unknown").strip()
                collapsed.click()
                page.wait_for_timeout(600)
                assert collapsed.get_attribute("aria-expanded") == "true", \
                    f"Accordion '{label}' did not expand"
            else:
                assert page.locator('input[type="checkbox"]').count() > 0, \
                    "No checkboxes found with all accordions expanded"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - accordion expanded", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_CAT_004_select_subcategory(self, page, cat, excel, report):
        tc, name = "EVT_CAT_004", "select_subcategory"
        t0 = time.time()
        try:
            cat.expand_all_accordions()
            page.wait_for_timeout(500)
            checkboxes = page.locator('input[type="checkbox"]')
            assert checkboxes.count() > 0, "No checkboxes found after expanding accordions"
            cb = checkboxes.first
            if cb.is_checked():
                cb.uncheck()
                page.wait_for_timeout(200)
            cb.check()
            page.wait_for_timeout(300)
            assert cb.is_checked(), "Checkbox was not checked after clicking"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - subcategory selected", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_CAT_005_deselect_subcategory(self, page, cat, excel, report):
        tc, name = "EVT_CAT_005", "deselect_subcategory"
        t0 = time.time()
        try:
            cat.expand_all_accordions()
            page.wait_for_timeout(500)
            checkboxes = page.locator('input[type="checkbox"]')
            assert checkboxes.count() > 0, "No checkboxes found"
            cb = checkboxes.first
            if not cb.is_checked():
                cb.check()
                page.wait_for_timeout(200)
            cb.uncheck()
            page.wait_for_timeout(300)
            assert not cb.is_checked(), "Checkbox still checked after uncheck"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - subcategory deselected", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_CAT_006_save_with_category_selected(self, page, cat, excel, report):
        tc, name = "EVT_CAT_006", "save_with_category_selected"
        t0 = time.time()
        try:
            cat.expand_all_accordions()
            page.wait_for_timeout(500)
            cb = page.locator('input[type="checkbox"]').first
            if not cb.is_checked():
                cb.check()
                page.wait_for_timeout(300)
            cat.click_save()
            saved = cat.verify_save_success(timeout=10000)
            assert saved, "No success notification after saving category selection"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - category saved successfully", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_CAT_007_expand_all_accordions(self, page, cat, excel, report):
        tc, name = "EVT_CAT_007", "expand_all_accordions"
        t0 = time.time()
        try:
            cat.expand_all_accordions()
            page.wait_for_timeout(800)
            collapsed = page.locator('button[aria-expanded="false"]')
            assert collapsed.count() == 0, \
                f"{collapsed.count()} accordion(s) still collapsed after expand_all"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - all accordions expanded", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_CAT_008_select_multiple_subcategories(self, page, cat, excel, report):
        tc, name = "EVT_CAT_008", "select_multiple_subcategories"
        t0 = time.time()
        try:
            cat.expand_all_accordions()
            page.wait_for_timeout(500)
            checkboxes = page.locator('input[type="checkbox"]')
            count = min(checkboxes.count(), 3)
            assert count > 0, "No checkboxes available"
            for i in range(count):
                cb = checkboxes.nth(i)
                if not cb.is_checked():
                    cb.check()
                    page.wait_for_timeout(200)
            checked = page.locator('input[type="checkbox"]:checked').count()
            assert checked >= count, f"Expected >= {count} checked, got {checked}"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - %d subcategories selected", tc, checked)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_CAT_009_save_multiple_categories(self, page, cat, excel, report):
        tc, name = "EVT_CAT_009", "save_multiple_categories"
        t0 = time.time()
        try:
            cat.expand_all_accordions()
            page.wait_for_timeout(500)
            checkboxes = page.locator('input[type="checkbox"]')
            to_select = min(checkboxes.count(), 3)
            assert to_select > 0, "No checkboxes available"
            for i in range(to_select):
                cb = checkboxes.nth(i)
                if not cb.is_checked():
                    cb.check()
                    page.wait_for_timeout(150)
            cat.click_save()
            saved = cat.verify_save_success(timeout=10000)
            assert saved, "No success notification after saving multiple categories"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - multiple categories saved", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_CAT_010_categories_persist_after_reload(
        self, page, shared_event, excel, report
    ):
        tc, name = "EVT_CAT_010", "categories_persist_after_reload"
        t0 = time.time()
        url = shared_event.get("url", "")
        try:
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            cat = EventCategoryPage(page)
            cat.go_to_category_tab()
            cat.expand_all_accordions()
            page.wait_for_timeout(500)

            checkboxes = page.locator('input[type="checkbox"]')
            assert checkboxes.count() > 0, "No checkboxes"
            cb = checkboxes.first
            if not cb.is_checked():
                cb.check()
                page.wait_for_timeout(300)
            cat.click_save()
            cat.verify_save_success(timeout=10000)

            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            cat2 = EventCategoryPage(page)
            cat2.go_to_category_tab()
            cat2.expand_all_accordions()
            page.wait_for_timeout(600)

            checked_after = page.locator('input[type="checkbox"]:checked').count()
            assert checked_after > 0, "No checkboxes remain checked after reload"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - %d categories persisted after reload", tc, checked_after)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise


# ── P2 Tests ──────────────────────────────────────────────────────────────────

class TestEventCategoryP2:
    """EVT_CAT_011 – EVT_CAT_015 : edge cases, navigation, UI verification."""

    def test_EVT_CAT_011_deselect_all_and_save(self, page, cat, excel, report):
        tc, name = "EVT_CAT_011", "deselect_all_and_save"
        t0 = time.time()
        try:
            cat.expand_all_accordions()
            page.wait_for_timeout(500)
            cat.deselect_all()
            page.wait_for_timeout(300)
            checked = page.locator('input[type="checkbox"]:checked').count()
            assert checked == 0, f"Expected 0 checked, got {checked}"
            cat.click_save()
            page.wait_for_timeout(2000)
            error_visible = page.get_by_role("alert").filter(
                has_text="error"
            ).count() > 0
            assert not error_visible, "Error shown after saving with no categories"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - deselect all and save OK", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_CAT_012_collapse_accordion(self, page, cat, excel, report):
        tc, name = "EVT_CAT_012", "collapse_accordion"
        t0 = time.time()
        try:
            cat.expand_all_accordions()
            page.wait_for_timeout(500)
            expanded = page.locator('button[aria-expanded="true"]').first
            assert expanded.is_visible(timeout=3000), "No expanded accordion found"
            expanded.click()
            page.wait_for_timeout(600)
            assert expanded.get_attribute("aria-expanded") == "false", \
                "Accordion did not collapse after clicking"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - accordion collapsed successfully", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_CAT_013_navigate_to_details_tab_and_back(self, page, cat, excel, report):
        tc, name = "EVT_CAT_013", "navigate_to_details_tab_and_back"
        t0 = time.time()
        try:
            cat.go_to_details_tab()
            page.wait_for_timeout(600)
            details_visible = page.get_by_label("Event Name", exact=True).count() > 0
            assert details_visible, "Event Name field not visible on Details tab"
            cat.go_to_category_tab()
            page.wait_for_timeout(600)
            accordions = page.locator("button[aria-expanded]").count()
            assert accordions > 0, "Category tab did not load after returning from Details"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - tab navigation works", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_CAT_014_all_five_tabs_visible(self, page, shared_event, excel, report):
        tc, name = "EVT_CAT_014", "all_five_tabs_visible"
        t0 = time.time()
        expected_tabs = [
            "Event Category", "Event Details", "Event Involvement",
            "Event Alignment", "Event Report",
        ]
        try:
            url = shared_event.get("url", "")
            assert url, "shared_event URL not available"
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            missing = []
            for tab_name in expected_tabs:
                tab = page.get_by_role("tab", name=tab_name, exact=True)
                if tab.count() == 0:
                    tab = page.get_by_text(tab_name, exact=True)
                if tab.count() == 0:
                    missing.append(tab_name)
            assert not missing, f"Tabs not found: {missing}"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - all 5 tabs present", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_CAT_015_save_button_visible(self, page, cat, excel, report):
        tc, name = "EVT_CAT_015", "save_button_visible"
        t0 = time.time()
        try:
            btn = page.get_by_role("button", name=re.compile(r"^Save$|^Submit$", re.I))
            if btn.count() == 0:
                btn = page.get_by_role("button", name=re.compile(r"Save|Submit", re.I))
            assert btn.count() > 0, "No Save/Submit button found on Category tab"
            assert btn.first.is_visible(timeout=3000), "Save button not visible"
            assert btn.first.is_enabled(), "Save button is disabled"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - Save button visible and enabled", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise
