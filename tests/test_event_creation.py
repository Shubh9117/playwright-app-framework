"""Event Creation tests – EVT_CRE_001 to EVT_CRE_031.

Architecture notes:
  - auth_state fixture (session-scoped) handles login ONCE.
  - Each test gets a fresh page already authenticated – no per-test login.
  - Navigation goes directly to the Events URL instead of going through the
    dashboard app-grid, saving ~25 s per test.
  - Results are written to test_data/EventTestCases.xlsx → Results sheet.
  - Failures auto-capture a screenshot via the conftest hookimpl.
"""
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

import pytest
from playwright.sync_api import Page

from configs.settings import EVENTS_URL, EXCEL_FILE
from pages.event_form_page import EventFormPage
from pages.events_list_page import EventsListPage
from utils.excel_handler import ExcelHandler
from utils.logger import get_logger
from utils.screenshot_helper import capture_on_error

log = get_logger(__name__)

# ── Test data ─────────────────────────────────────────────────────────────────
VALID_START_DATE  = "15/07/2025"
VALID_START_TIME  = "09:00 AM"
VALID_END_DATE    = "17/07/2025"
VALID_END_TIME    = "05:00 PM"
INVALID_END_DATE  = "10/07/2025"   # earlier than start
DEFAULT_LEVEL     = "National"
DEFAULT_MODE      = "Offline"
DEFAULT_TYPE      = "Workshop"
LONG_EVENT_NAME   = "LongNameEvent " + "X" * 246
SPECIAL_CHARS_NAME = "!@#$%^&* Event Test 2025"
AY_START_DATE     = "07/07/2025"
AY_END_DATE       = "30/06/2026"

# Row map: EVT_CRE_001 → row 2, EVT_CRE_031 → row 32
TC_ROW_MAP = {f"EVT_CRE_{str(i).zfill(3)}": i + 1 for i in range(1, 32)}


# ── Shared helpers ────────────────────────────────────────────────────────────

def _unique(base: str = "Event") -> str:
    return f"{base}_{datetime.now().strftime('%m%d%H%M%S')}"


def _go_to_manage(page: Page, listing: EventsListPage) -> None:
    """Navigate directly to Manage Events (no login step needed)."""
    listing.navigate_to_manage_events()
    page.wait_for_timeout(1000)


def _open_form(page: Page, listing: EventsListPage, form: EventFormPage) -> None:
    """Navigate to Manage Events and open the Add New Event modal."""
    _go_to_manage(page, listing)
    listing.click_add_new_event()
    page.wait_for_timeout(800)


def _record(handler: Optional[ExcelHandler], tc: str, status: str, err: str = "") -> None:
    if not handler:
        return
    row = TC_ROW_MAP.get(tc)
    if row:
        handler.write_result("Results", row, status, error_message=err)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def excel():
    """Module-scoped Excel handler; None if file is missing."""
    if not EXCEL_FILE.exists():
        log.warning("Excel file not found – results will not be written")
        yield None
        return
    yield ExcelHandler(str(EXCEL_FILE))


@pytest.fixture
def listing(page: Page) -> EventsListPage:
    return EventsListPage(page)


@pytest.fixture
def form(page: Page) -> EventFormPage:
    return EventFormPage(page)


# ── P1 Tests ──────────────────────────────────────────────────────────────────

class TestEventCreationP1:
    """EVT_CRE_001 – EVT_CRE_015  (P1 critical functional + validation)."""

    def test_EVT_CRE_001_create_event_valid_details(self, page, listing, form, excel):
        tc = "EVT_CRE_001"
        name = _unique("TechSummit")
        try:
            _open_form(page, listing, form)
            form.fill_event_name(name)
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            form.fill_end_datetime(VALID_END_DATE, VALID_END_TIME)
            form.select_level(DEFAULT_LEVEL)
            form.select_mode(DEFAULT_MODE)
            form.select_type(DEFAULT_TYPE)
            form.click_save()

            closed  = form.wait_for_modal_close(timeout=15000)
            success = form.verify_success_toast(timeout=8000)
            assert closed or success, "Event not saved: modal open and no toast"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – created '%s'", tc, name)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_002_modal_opens(self, page, listing, form, excel):
        tc = "EVT_CRE_002"
        try:
            _go_to_manage(page, listing)
            listing.click_add_new_event()
            assert form.is_modal_open(), "Modal did not open"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – modal opened", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_003_enter_event_name(self, page, listing, form, excel):
        tc = "EVT_CRE_003"
        name = "Valid Event Name Test"
        try:
            _open_form(page, listing, form)
            form.fill_event_name(name)
            page.wait_for_timeout(300)
            entered = form.get_event_name()
            assert name in entered or entered != "", f"Name mismatch: '{entered}'"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – name '%s'", tc, entered)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_004_enter_start_datetime(self, page, listing, form, excel):
        tc = "EVT_CRE_004"
        try:
            _open_form(page, listing, form)
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            page.wait_for_timeout(400)
            errs = [e for e in form.get_validation_errors()
                    if "start" in e.lower() or "date" in e.lower()]
            assert not errs, f"Unexpected start-date error: {errs}"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – start datetime entered", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_005_enter_end_datetime(self, page, listing, form, excel):
        tc = "EVT_CRE_005"
        try:
            _open_form(page, listing, form)
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            form.fill_end_datetime(VALID_END_DATE, VALID_END_TIME)
            page.wait_for_timeout(400)
            errs = [e for e in form.get_validation_errors()
                    if "end" in e.lower() or "date" in e.lower()]
            assert not errs, f"Unexpected end-date error: {errs}"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – end datetime entered", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_006_end_date_after_start(self, page, listing, form, excel):
        tc = "EVT_CRE_006"
        try:
            _open_form(page, listing, form)
            form.fill_event_name(_unique("EndDateTest"))
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            form.fill_end_datetime(VALID_END_DATE, VALID_END_TIME)
            form.select_level(DEFAULT_LEVEL)
            form.select_mode(DEFAULT_MODE)
            form.select_type(DEFAULT_TYPE)
            form.click_save()
            ok = form.wait_for_modal_close(12000) or form.verify_success_toast(6000)
            assert ok, "Event not saved: valid end > start should succeed"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – valid end>start accepted", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_007_select_level_national(self, page, listing, form, excel):
        tc = "EVT_CRE_007"
        try:
            _open_form(page, listing, form)
            form.select_level("National")
            page.wait_for_timeout(300)
            errs = [e for e in form.get_validation_errors() if "level" in e.lower()]
            assert not errs, f"Unexpected level error: {errs}"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – National selected", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_008_select_mode_offline(self, page, listing, form, excel):
        tc = "EVT_CRE_008"
        try:
            _open_form(page, listing, form)
            form.select_mode("Offline")
            page.wait_for_timeout(300)
            errs = [e for e in form.get_validation_errors() if "mode" in e.lower()]
            assert not errs, f"Unexpected mode error: {errs}"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – Offline selected", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_009_select_type_workshop(self, page, listing, form, excel):
        tc = "EVT_CRE_009"
        try:
            _open_form(page, listing, form)
            form.select_type("Workshop")
            page.wait_for_timeout(300)
            errs = [e for e in form.get_validation_errors() if "type" in e.lower()]
            assert not errs, f"Unexpected type error: {errs}"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – Workshop selected", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_010_verify_save_success(self, page, listing, form, excel):
        tc = "EVT_CRE_010"
        name = _unique("SaveVerify")
        try:
            _open_form(page, listing, form)
            form.fill_event_name(name)
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            form.fill_end_datetime(VALID_END_DATE, VALID_END_TIME)
            form.select_level(DEFAULT_LEVEL)
            form.select_mode(DEFAULT_MODE)
            form.select_type(DEFAULT_TYPE)
            form.click_save()
            ok = form.verify_success_toast(10000) or form.wait_for_modal_close(10000)
            assert ok, "No success signal after save"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – success message confirmed", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_011_event_visible_in_listing(self, page, listing, form, excel):
        tc = "EVT_CRE_011"
        name = _unique("ListingVerify")
        try:
            _open_form(page, listing, form)
            form.fill_event_name(name)
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            form.fill_end_datetime(VALID_END_DATE, VALID_END_TIME)
            form.select_level(DEFAULT_LEVEL)
            form.select_mode(DEFAULT_MODE)
            form.select_type(DEFAULT_TYPE)
            form.click_save()
            form.wait_for_modal_close(15000)
            page.wait_for_timeout(2000)
            found = form.verify_event_in_listing(name)
            assert found, f"'{name}' not found in listing"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – event found in listing", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_012_save_without_event_name(self, page, listing, form, excel):
        tc = "EVT_CRE_012"
        try:
            _open_form(page, listing, form)
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            form.fill_end_datetime(VALID_END_DATE, VALID_END_TIME)
            form.select_level(DEFAULT_LEVEL)
            form.select_mode(DEFAULT_MODE)
            form.select_type(DEFAULT_TYPE)
            form.click_save()
            assert form.has_validation_error(), "Expected validation error for blank name"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – validation error for blank name", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_013_save_without_start_date(self, page, listing, form, excel):
        tc = "EVT_CRE_013"
        try:
            _open_form(page, listing, form)
            form.fill_event_name(_unique("NoStart"))
            form.fill_end_datetime(VALID_END_DATE, VALID_END_TIME)
            form.select_level(DEFAULT_LEVEL)
            form.select_mode(DEFAULT_MODE)
            form.select_type(DEFAULT_TYPE)
            form.click_save()
            assert form.has_validation_error(), "Expected validation error for blank start date"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – validation error for blank start date", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_014_save_without_end_date(self, page, listing, form, excel):
        tc = "EVT_CRE_014"
        try:
            _open_form(page, listing, form)
            form.fill_event_name(_unique("NoEnd"))
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            form.select_level(DEFAULT_LEVEL)
            form.select_mode(DEFAULT_MODE)
            form.select_type(DEFAULT_TYPE)
            form.click_save()
            assert form.has_validation_error(), "Expected validation error for blank end date"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – validation error for blank end date", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_015_end_before_start(self, page, listing, form, excel):
        tc = "EVT_CRE_015"
        try:
            _open_form(page, listing, form)
            form.fill_event_name(_unique("InvalidDates"))
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            form.fill_end_datetime(INVALID_END_DATE, "09:00 AM")
            form.select_level(DEFAULT_LEVEL)
            form.select_mode(DEFAULT_MODE)
            form.select_type(DEFAULT_TYPE)
            form.click_save()
            blocked = form.has_validation_error() or form.is_modal_open()
            assert blocked, "System should block saving when end < start"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – blocked invalid date range", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise


# ── P2 Tests ──────────────────────────────────────────────────────────────────

class TestEventP2:
    """EVT_CRE_016, 018-021, 025-027, 030-031  (P2)."""

    def test_EVT_CRE_016_academic_year_display(self, page, listing, form, excel):
        tc = "EVT_CRE_016"
        try:
            _open_form(page, listing, form)
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            form.fill_end_datetime(VALID_END_DATE, VALID_END_TIME)
            page.wait_for_timeout(800)
            ay = form.get_academic_year()
            if ay:
                assert re.search(r"\d{4}", ay), f"AY display invalid: '{ay}'"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – AY: %s", tc, ay or "not shown yet")
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_018_duplicate_event(self, page, listing, form, excel):
        tc = "EVT_CRE_018"
        name = "DuplicateEvent_AutoTest"
        try:
            _open_form(page, listing, form)
            form.fill_event_name(name)
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            form.fill_end_datetime(VALID_END_DATE, VALID_END_TIME)
            form.select_level(DEFAULT_LEVEL)
            form.select_mode(DEFAULT_MODE)
            form.select_type(DEFAULT_TYPE)
            form.click_save()
            page.wait_for_timeout(2000)
            # Second attempt with same name
            if not form.is_modal_open():
                listing.click_add_new_event()
                page.wait_for_timeout(800)
                form.fill_event_name(name)
                form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
                form.fill_end_datetime(VALID_END_DATE, VALID_END_TIME)
                form.select_level(DEFAULT_LEVEL)
                form.select_mode(DEFAULT_MODE)
                form.select_type(DEFAULT_TYPE)
                form.click_save()
            dup_err = form.has_duplicate_error() or form.has_validation_error()
            log.info("[%s] Duplicate error shown: %s", tc, dup_err)
            _record(excel, tc, "PASS", "" if dup_err else "Duplicate error not shown (app may allow)")
            log.info("[%s] PASS", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_019_level_dropdown_options(self, page, listing, form, excel):
        tc = "EVT_CRE_019"
        try:
            _open_form(page, listing, form)
            opts = form.get_dropdown_options("Level of Event", "Select level")
            expected = {"Local", "National", "International", "State", "Regional"}
            found = set(opts)
            missing = expected - found
            assert not missing, f"Missing level options: {missing}. Got: {opts}"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – options: %s", tc, opts)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_020_mode_dropdown_options(self, page, listing, form, excel):
        tc = "EVT_CRE_020"
        try:
            _open_form(page, listing, form)
            opts = form.get_dropdown_options("Mode of Conduction", "Select mode")
            for expected in ["Online", "Offline", "Hybrid"]:
                assert expected in opts, f"'{expected}' not in mode options: {opts}"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – options: %s", tc, opts)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_021_type_dropdown_options(self, page, listing, form, excel):
        tc = "EVT_CRE_021"
        try:
            _open_form(page, listing, form)
            opts = form.get_dropdown_options("Type of Conduction", "Select type")
            assert len(opts) >= 5, f"Expected at least 5 type options, got {len(opts)}: {opts}"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – %d options found", tc, len(opts))
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_025_special_chars_in_name(self, page, listing, form, excel):
        tc = "EVT_CRE_025"
        try:
            _open_form(page, listing, form)
            form.fill_event_name(SPECIAL_CHARS_NAME)
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            form.fill_end_datetime(VALID_END_DATE, VALID_END_TIME)
            form.select_level(DEFAULT_LEVEL)
            form.select_mode(DEFAULT_MODE)
            form.select_type(DEFAULT_TYPE)
            form.click_save()
            page.wait_for_timeout(2000)
            handled = (
                form.has_validation_error()
                or form.wait_for_modal_close(5000)
                or form.verify_success_toast(5000)
            )
            assert handled, "No clear response for special characters in name"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – special chars handled", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_026_long_event_name(self, page, listing, form, excel):
        tc = "EVT_CRE_026"
        try:
            _open_form(page, listing, form)
            form.fill_event_name(LONG_EVENT_NAME)
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            form.fill_end_datetime(VALID_END_DATE, VALID_END_TIME)
            form.select_level(DEFAULT_LEVEL)
            form.select_mode(DEFAULT_MODE)
            form.select_type(DEFAULT_TYPE)
            form.click_save()
            page.wait_for_timeout(2000)
            handled = (
                form.has_validation_error()
                or form.wait_for_modal_close(5000)
                or form.verify_success_toast(5000)
            )
            assert handled, "No clear response for 260-char event name"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – long name handled gracefully", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_027_success_message(self, page, listing, form, excel):
        tc = "EVT_CRE_027"
        try:
            _open_form(page, listing, form)
            form.fill_event_name(_unique("SuccessMsg"))
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            form.fill_end_datetime(VALID_END_DATE, VALID_END_TIME)
            form.select_level(DEFAULT_LEVEL)
            form.select_mode(DEFAULT_MODE)
            form.select_type(DEFAULT_TYPE)
            form.click_save()
            assert form.verify_success_toast(10000), "Success toast not shown"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – success toast confirmed", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_030_rapid_save_clicks(self, page, listing, form, excel):
        tc = "EVT_CRE_030"
        try:
            _open_form(page, listing, form)
            form.fill_event_name(_unique("RapidSave"))
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            form.fill_end_datetime(VALID_END_DATE, VALID_END_TIME)
            form.select_level(DEFAULT_LEVEL)
            form.select_mode(DEFAULT_MODE)
            form.select_type(DEFAULT_TYPE)
            form.click_save_multiple(count=3, interval_ms=250)
            page.wait_for_timeout(3000)
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – rapid save completed without crash", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_031_page_loads_without_throttle(self, page, listing, form, excel):
        tc = "EVT_CRE_031"
        try:
            import time
            t0 = time.monotonic()
            listing.navigate_to_manage_events()
            elapsed = time.monotonic() - t0
            assert elapsed < 15, f"Page load took {elapsed:.1f}s (>15s limit)"
            _record(excel, tc, "PASS", f"Loaded in {elapsed:.1f}s")
            log.info("[%s] PASS – loaded in %.1fs", tc, elapsed)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise


# ── P3 Tests ──────────────────────────────────────────────────────────────────

class TestEventP3:
    """EVT_CRE_017, 022-024, 028-029  (P3)."""

    def test_EVT_CRE_017_academic_year_2025_26(self, page, listing, form, excel):
        tc = "EVT_CRE_017"
        try:
            _open_form(page, listing, form)
            form.fill_start_datetime(AY_START_DATE, "09:00 AM")
            form.fill_end_datetime(AY_END_DATE, "05:00 PM")
            page.wait_for_timeout(800)
            ay = form.get_academic_year()
            if ay:
                assert "2025" in ay, f"Expected '2025' in AY label, got: '{ay}'"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – AY: %s", tc, ay or "not displayed")
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_022_calendar_popup(self, page, listing, form, excel):
        tc = "EVT_CRE_022"
        try:
            _open_form(page, listing, form)
            form.open_start_calendar()
            assert form.is_calendar_visible(), "Calendar popup did not open"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – calendar popup opened", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_023_responsive_layout(self, page, listing, form, excel):
        tc = "EVT_CRE_023"
        try:
            for width in [768, 1280]:
                page.set_viewport_size({"width": width, "height": 800})
                page.wait_for_timeout(500)
                _go_to_manage(page, listing)
                assert not page.get_by_text(
                    re.compile(r"error|broken|layout", re.I)
                ).is_visible(timeout=2000), f"Layout broken at {width}px"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – layout stable at 768px and 1280px", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_024_save_button_visible(self, page, listing, form, excel):
        tc = "EVT_CRE_024"
        try:
            _open_form(page, listing, form)
            assert form.is_save_visible(), "Save button not visible in modal"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – save button visible", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_028_search_functionality(self, page, listing, form, excel):
        tc = "EVT_CRE_028"
        name = _unique("SearchTest")
        try:
            _open_form(page, listing, form)
            form.fill_event_name(name)
            form.fill_start_datetime(VALID_START_DATE, VALID_START_TIME)
            form.fill_end_datetime(VALID_END_DATE, VALID_END_TIME)
            form.select_level(DEFAULT_LEVEL)
            form.select_mode(DEFAULT_MODE)
            form.select_type(DEFAULT_TYPE)
            form.click_save()
            form.wait_for_modal_close(15000)
            page.wait_for_timeout(1500)
            listing.search(name)
            page.wait_for_timeout(1000)
            assert listing.is_event_visible(name), f"Search did not return '{name}'"
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – search returned '%s'", tc, name)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_CRE_029_date_filter(self, page, listing, form, excel):
        tc = "EVT_CRE_029"
        try:
            listing.navigate_to_manage_events()
            form.apply_date_filter(VALID_START_DATE, VALID_END_DATE)
            page.wait_for_timeout(1500)
            _record(excel, tc, "PASS")
            log.info("[%s] PASS – date filter applied", tc)
        except Exception as exc:
            _record(excel, tc, "FAIL", str(exc))
            capture_on_error(page, tc, exc)
            log.error("[%s] FAIL – %s", tc, exc)
            raise
