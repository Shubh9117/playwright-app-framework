"""Event Details tab tests – EVT_DET_001 to EVT_DET_015.

Flow:
  - All tests navigate to the ONE session-scoped shared event (from conftest).
  - No per-test event creation; the shared event is reused across all 15 tests.
  - Each test gets a fresh browser context (via the `page` fixture) so there is
    no cross-test state pollution.
  - Tests 009-012 (add/delete row) track the row count from whatever baseline
    exists when the test starts, so accumulated state from prior saves is safe.

Results go to:
  - The session-level timestamped Excel report (via `report` fixture)
  - The legacy DetailsResults sheet in EventTestCases.xlsx (via `excel` fixture)
"""
import re
import time
from datetime import datetime
from typing import Optional

import pytest
from playwright.sync_api import Page

from configs.settings import EXCEL_FILE, TIMEOUT_LONG, TIMEOUT_NETWORK
from pages.event_details_page import EventDetailsPage
from utils.excel_handler import ExcelHandler
from utils.helpers import wait_for_loader_gone
from utils.logger import get_logger
from utils.report_manager import ReportManager
from utils.screenshot_helper import capture_on_error

log = get_logger(__name__)

MODULE = "Event Details"

# ── Test data ─────────────────────────────────────────────────────────────────
VENUE_TEXT      = "Main Auditorium, Block A"
AGENCY_NAME     = "Tech Innovations Pvt. Ltd."
AGENCY_AMOUNT   = "75000"
AGENCY_NAME_2   = "Global Research Corp."
AGENCY_AMOUNT_2 = "50000"
RP_NAME         = "Dr. Johnson"
RP_DESIG        = "Professor"
RP_AFFIL        = "State University"
RP_AMOUNT       = "10000"
RP_NAME_2       = "Mr. Kumar"
RP_DESIG_2      = "Industry Expert"
RP_AFFIL_2      = "Tech Corp"
BRIEF_DESC      = "This event aims to bring together faculty and students for knowledge exchange."
GEOIMAGE_NAME   = "Venue Photo 1"

TC_ROW_MAP = {f"EVT_DET_{str(i).zfill(3)}": i + 1 for i in range(1, 16)}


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
            handler.write_result("DetailsResults", row, status, error_message=err)
    if rm:
        rm.write(tc, MODULE, test_name, status, err, exec_time, screenshot)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def excel():
    """Legacy Excel handler for EventTestCases.xlsx (optional)."""
    if not EXCEL_FILE.exists():
        log.warning("Excel file not found – legacy results will not be written")
        yield None
        return
    yield ExcelHandler(str(EXCEL_FILE))


@pytest.fixture
def det(page: Page, shared_event: dict) -> EventDetailsPage:
    """Fresh page navigated to the shared event's Event Details tab."""
    url = shared_event.get("url", "")
    assert url, "shared_event URL is empty; check that event creation succeeded"
    page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
    wait_for_loader_gone(page)
    d = EventDetailsPage(page)
    d.go_to_details_tab()
    return d


# ── P1 Tests ──────────────────────────────────────────────────────────────────

class TestEventDetailsP1:
    """EVT_DET_001 – 008 : core Event Details tab functionality."""

    def test_EVT_DET_001_page_sections_visible(self, page, det, excel, report):
        tc, name = "EVT_DET_001", "page_sections_visible"
        t0 = time.time()
        try:
            missing = []
            if not det.is_venue_visible():
                missing.append("Venue")
            if not det.is_description_editor_visible():
                missing.append("Brief Description editor")
            if not det.is_outcome_field_visible():
                missing.append("Outcome of Event dropdown")
            if not det.is_documents_section_visible():
                missing.append("Add Relevant Documents")
            if not det.is_geotagged_section_visible():
                missing.append("Add Geotagged Images")
            if not det.is_save_button_visible():
                missing.append("Save button")
            assert not missing, f"Missing sections: {missing}"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - all sections visible", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_DET_002_venue_field_accepts_text(self, page, det, excel, report):
        tc, name = "EVT_DET_002", "venue_field_accepts_text"
        t0 = time.time()
        try:
            assert det.is_venue_visible(), "Venue field not visible"
            det.fill_venue(VENUE_TEXT)
            page.wait_for_timeout(200)
            val = det.get_venue()
            assert val.strip() != "", f"Venue field retained nothing. Got: '{val}'"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - venue input accepted: '%s'", tc, val)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_DET_003_fill_venue_and_save(self, page, det, excel, report):
        tc, name = "EVT_DET_003", "fill_venue_and_save"
        t0 = time.time()
        try:
            det.fill_venue(VENUE_TEXT)
            det.click_save()
            saved = det.verify_save_success(timeout=10000)
            assert saved, "No success notification after saving venue"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - venue saved", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_DET_004_add_sponsored_agency_and_save(self, page, det, excel, report):
        tc, name = "EVT_DET_004", "add_sponsored_agency_and_save"
        t0 = time.time()
        try:
            # Add a row if none exists
            if det.get_sponsored_row_count() == 0:
                det.click_add_sponsored_agency()
                page.wait_for_timeout(500)
            assert det.get_sponsored_row_count() > 0, "No sponsored agency row found"
            det.fill_sponsored_agency(AGENCY_NAME, AGENCY_AMOUNT, row_index=0)
            det.click_save()
            saved = det.verify_save_success(timeout=10000)
            assert saved, "No success after saving sponsored agency data"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - sponsored agency saved: %s", tc, AGENCY_NAME)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_DET_005_add_resource_person_and_save(self, page, det, excel, report):
        tc, name = "EVT_DET_005", "add_resource_person_and_save"
        t0 = time.time()
        try:
            if det.get_resource_person_row_count() == 0:
                det.click_add_resource_person()
                page.wait_for_timeout(500)
            assert det.get_resource_person_row_count() > 0, "No resource person row found"
            det.fill_resource_person(
                name=RP_NAME, designation=RP_DESIG,
                affiliation=RP_AFFIL, amount=RP_AMOUNT, row_index=0,
            )
            det.click_save()
            saved = det.verify_save_success(timeout=10000)
            assert saved, "No success after saving resource person"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - resource person saved: %s", tc, RP_NAME)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_DET_006_brief_description_editor_visible(self, page, det, excel, report):
        tc, name = "EVT_DET_006", "brief_description_editor_visible"
        t0 = time.time()
        try:
            assert det.is_description_editor_visible(), "Brief Description editor not visible"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - description editor visible", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_DET_007_outcome_dropdown_has_options(self, page, det, excel, report):
        tc, name = "EVT_DET_007", "outcome_dropdown_has_options"
        t0 = time.time()
        try:
            assert det.is_outcome_field_visible(), "Outcome field not visible"
            options = det.get_outcome_dropdown_options()
            assert len(options) > 0, "Outcome dropdown opened but returned no options"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - %d outcome option(s): %s", tc, len(options), options[:3])
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_DET_008_fill_all_details_and_save(self, page, det, excel, report):
        tc, name = "EVT_DET_008", "fill_all_details_and_save"
        t0 = time.time()
        try:
            det.fill_venue(VENUE_TEXT)
            page.wait_for_timeout(150)
            if det.get_sponsored_row_count() == 0:
                det.click_add_sponsored_agency()
                page.wait_for_timeout(400)
            det.fill_sponsored_agency(AGENCY_NAME, AGENCY_AMOUNT, row_index=0)
            page.wait_for_timeout(150)
            if det.get_resource_person_row_count() == 0:
                det.click_add_resource_person()
                page.wait_for_timeout(400)
            det.fill_resource_person(
                name=RP_NAME, designation=RP_DESIG,
                affiliation=RP_AFFIL, row_index=0,
            )
            page.wait_for_timeout(150)
            det.fill_brief_description(BRIEF_DESC)
            page.wait_for_timeout(150)
            det.click_save()
            saved = det.verify_save_success(timeout=12000)
            assert saved, "No success notification after filling all Event Details fields"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - all details fields saved", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise


# ── P2 Tests ──────────────────────────────────────────────────────────────────

class TestEventDetailsP2:
    """EVT_DET_009 – 015 : row management, persistence, documents."""

    def test_EVT_DET_009_add_second_sponsored_agency_row(
        self, page, shared_event, excel, report
    ):
        tc, name = "EVT_DET_009", "add_second_sponsored_agency_row"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "Shared event URL not available"
            det = EventDetailsPage(page)
            det.navigate_to(url)

            initial = det.get_sponsored_row_count()
            det.click_add_sponsored_agency()
            page.wait_for_timeout(500)
            after_first = det.get_sponsored_row_count()
            assert after_first > initial, \
                f"Row count did not increase after first add: {initial} -> {after_first}"

            det.click_add_sponsored_agency()
            page.wait_for_timeout(500)
            after_second = det.get_sponsored_row_count()
            assert after_second > after_first, \
                f"Row count did not increase after second add: {after_first} -> {after_second}"

            det.fill_sponsored_agency(AGENCY_NAME, AGENCY_AMOUNT, row_index=after_first - 1)
            det.fill_sponsored_agency(AGENCY_NAME_2, AGENCY_AMOUNT_2, row_index=after_second - 1)
            det.click_save()
            saved = det.verify_save_success(timeout=10000)
            assert saved, "No success after saving two sponsor rows"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - sponsor rows added (%d->%d->%d)",
                     tc, initial, after_first, after_second)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_DET_010_delete_sponsored_agency_row(
        self, page, shared_event, excel, report
    ):
        tc, name = "EVT_DET_010", "delete_sponsored_agency_row"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "Shared event URL not available"
            det = EventDetailsPage(page)
            det.navigate_to(url)

            # Ensure at least one row exists
            det.click_add_sponsored_agency()
            page.wait_for_timeout(500)
            before = det.get_sponsored_row_count()
            assert before >= 1, f"Expected >= 1 row after adding, got {before}"

            det.delete_sponsored_agency_row(row_index=0)
            page.wait_for_timeout(600)
            after = det.get_sponsored_row_count()
            assert after < before, \
                f"Row count did not decrease: before={before}, after={after}"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - sponsor row deleted: %d -> %d", tc, before, after)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_DET_011_add_second_resource_person_row(
        self, page, shared_event, excel, report
    ):
        tc, name = "EVT_DET_011", "add_second_resource_person_row"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "Shared event URL not available"
            det = EventDetailsPage(page)
            det.navigate_to(url)

            initial = det.get_resource_person_row_count()
            det.click_add_resource_person()
            page.wait_for_timeout(500)
            after_first = det.get_resource_person_row_count()
            assert after_first > initial, \
                f"Row count did not increase after first add: {initial} -> {after_first}"

            det.click_add_resource_person()
            page.wait_for_timeout(500)
            after_second = det.get_resource_person_row_count()
            assert after_second > after_first, \
                f"Row count did not increase after second add: {after_first} -> {after_second}"

            det.fill_resource_person(RP_NAME, RP_DESIG, RP_AFFIL, row_index=after_first - 1)
            det.fill_resource_person(RP_NAME_2, RP_DESIG_2, RP_AFFIL_2, row_index=after_second - 1)
            det.click_save()
            saved = det.verify_save_success(timeout=10000)
            assert saved, "No success after saving two resource person rows"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - resource person rows added (%d->%d->%d)",
                     tc, initial, after_first, after_second)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_DET_012_delete_resource_person_row(
        self, page, shared_event, excel, report
    ):
        tc, name = "EVT_DET_012", "delete_resource_person_row"
        t0 = time.time()
        try:
            url = shared_event.get("url", "")
            assert url, "Shared event URL not available"
            det = EventDetailsPage(page)
            det.navigate_to(url)

            det.click_add_resource_person()
            page.wait_for_timeout(500)
            before = det.get_resource_person_row_count()
            assert before >= 1, f"Expected >= 1 row after adding, got {before}"

            det.delete_resource_person_row(row_index=0)
            page.wait_for_timeout(600)
            after = det.get_resource_person_row_count()
            assert after < before, \
                f"Row count did not decrease: before={before}, after={after}"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - resource person deleted: %d -> %d", tc, before, after)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_DET_013_geotagged_image_name_fillable(self, page, det, excel, report):
        tc, name = "EVT_DET_013", "geotagged_image_name_fillable"
        t0 = time.time()
        try:
            assert det.is_geotagged_section_visible(), "Geotagged Images section not visible"
            det.fill_geotagged_image_name(GEOIMAGE_NAME, row_index=0)
            page.wait_for_timeout(200)
            inputs = page.get_by_placeholder(re.compile(r"Image name", re.I))
            assert inputs.count() > 0, "Image name input not found"
            val = inputs.first.input_value()
            assert val.strip() != "", f"Image name field retained nothing. Got: '{val}'"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - geotagged image name: '%s'", tc, val)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_DET_014_venue_persists_after_save_and_reload(
        self, page, det, excel, report
    ):
        tc, name = "EVT_DET_014", "venue_persists_after_save_and_reload"
        t0 = time.time()
        try:
            unique_venue = f"AutoTest Hall {datetime.now().strftime('%H%M%S')}"
            det.fill_venue(unique_venue)
            det.click_save()
            saved = det.verify_save_success(timeout=10000)
            assert saved, "No success notification after saving venue"

            current_url = page.url
            page.goto(current_url, wait_until="networkidle", timeout=TIMEOUT_LONG)
            wait_for_loader_gone(page)
            det2 = EventDetailsPage(page)
            det2.go_to_details_tab()
            page.wait_for_timeout(400)

            reloaded = det2.get_venue()
            assert unique_venue in reloaded, \
                f"Venue did not persist. Expected '{unique_venue}', got '{reloaded}'"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - venue persisted: '%s'", tc, reloaded)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise

    def test_EVT_DET_015_documents_section_and_save_enabled(
        self, page, det, excel, report
    ):
        tc, name = "EVT_DET_015", "documents_section_and_save_enabled"
        t0 = time.time()
        try:
            assert det.is_documents_section_visible(), \
                "Add Relevant Documents section not visible"
            assert det.is_save_button_visible(), "Save button not visible"
            assert det.is_save_button_enabled(), "Save button is disabled"
            _record(excel, report, tc, name, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS - Documents section visible; Save enabled", tc)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, name, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL - %s", tc, exc)
            raise
