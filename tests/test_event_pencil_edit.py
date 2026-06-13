"""Pencil / inline-edit modal tests – EVT_PEN_001 to EVT_PEN_010.

Flow:
  - A module-scoped `pencil_event` fixture creates ONE fresh event for this suite.
  - Each test navigates to Manage Events, searches for the current event name,
    clicks BTN[0] (pencil icon), edits one or more fields, and saves.
  - When a test renames the event, it calls _update_name() so subsequent tests
    can still locate the event in the listing by its current name.
  - URL stays at /apps/Events throughout (pencil modal, not full edit page).
"""
import re
import time
from datetime import datetime
from typing import Optional

import pytest
from playwright.sync_api import Browser, Page

from configs import settings
from configs.settings import EXCEL_FILE, TIMEOUT_LONG
from pages.event_form_page import EventFormPage
from pages.events_list_page import EventsListPage
from utils.excel_handler import ExcelHandler
from utils.helpers import wait_for_loader_gone
from utils.logger import get_logger
from utils.report_manager import ReportManager
from utils.screenshot_helper import capture_on_error

log = get_logger(__name__)

MODULE = "Event Pencil Edit"

# ── Test data ──────────────────────────────────────────────────────────────────
START_DATE = "10/08/2025"
START_TIME = "10:00 AM"
END_DATE   = "12/08/2025"
END_TIME   = "06:00 PM"

LEVEL_NATIONAL      = "National"
LEVEL_INTERNATIONAL = "International"
MODE_ONLINE         = "Online"
MODE_OFFLINE        = "Offline"
MODE_HYBRID         = "Hybrid"
TYPE_WORKSHOP       = "Workshop"
TYPE_CONFERENCE     = "Conference"
TYPE_SEMINAR        = "Seminar"

TC_ROW_MAP = {f"EVT_PEN_{str(i).zfill(3)}": i + 1 for i in range(1, 11)}

# Module-level name tracker: updated whenever a test renames the event.
_state: dict = {"name": ""}


def _update_name(new_name: str) -> None:
    _state["name"] = new_name


def _current_name() -> str:
    return _state["name"]


# ── Helpers ────────────────────────────────────────────────────────────────────

def _unique(base: str = "PenEdit") -> str:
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
            handler.write_result("PencilEditResults", row, status, error_message=err)
    if rm:
        rm.write(tc, MODULE, test_name, status, err, exec_time, screenshot)


def _open_pencil_modal(page: Page) -> EventFormPage:
    """Navigate to listing, search for current event name, click pencil."""
    name = _current_name()
    assert name, "pencil_event name not tracked — event creation may have failed"
    listing = EventsListPage(page)
    listing.navigate_to_manage_events()
    listing.search(name)
    page.wait_for_timeout(800)
    listing.click_edit_modal(name)
    form = EventFormPage(page)
    form.wait_for_modal()
    return form


def _fill_mode_details(page: Page, mode: str) -> None:
    """Fill conditional fields that appear after selecting Online or Hybrid mode."""
    dialog = page.get_by_role("dialog")
    if mode in (MODE_ONLINE, MODE_HYBRID):
        url_field = dialog.get_by_label(
            re.compile(r"(Online\s*)?Link|URL|Meeting\s*Link", re.I)
        )
        if url_field.count() == 0:
            url_field = dialog.get_by_placeholder(
                re.compile(r"https?://|url|link", re.I)
            )
        if url_field.count() > 0:
            try:
                url_field.first.wait_for(state="visible", timeout=3000)
                url_field.first.fill("https://meet.example.com/event")
                log.debug("Filled online URL for mode '%s'", mode)
            except Exception:
                pass

    if mode == MODE_HYBRID:
        venue_field = dialog.get_by_label(re.compile(r"Venue|Location|Place", re.I))
        if venue_field.count() == 0:
            venue_field = dialog.get_by_placeholder(
                re.compile(r"venue|location|place", re.I)
            )
        if venue_field.count() > 0:
            try:
                venue_field.first.wait_for(state="visible", timeout=3000)
                if not venue_field.first.input_value():
                    venue_field.first.fill("Main Auditorium")
                log.debug("Filled venue field for Hybrid mode")
            except Exception:
                pass


# ── Fixtures ───────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def pencil_event(browser: Browser, auth_state: str):
    """Create ONE event dedicated to pencil edit tests; yield name and URL."""
    ctx = browser.new_context(
        storage_state=auth_state,
        no_viewport=True,
    )
    pg = ctx.new_page()
    name = f"PencilEvent_{datetime.now().strftime('%m%d%H%M%S')}"
    edit_url = ""
    try:
        listing = EventsListPage(pg)
        form    = EventFormPage(pg)
        listing.navigate_to_manage_events()
        listing.click_add_new_event()
        form.fill_event_name(name)
        form.fill_start_datetime("15/07/2025", "09:00 AM")
        form.fill_end_datetime("17/07/2025", "05:00 PM")
        form.select_level("National")
        form.select_mode("Offline")
        form.select_type("Workshop")
        form.click_save()
        form.wait_for_modal_close(timeout=15000)
        pg.wait_for_timeout(1500)

        from pages.events_list_page import _is_detail_url
        if _is_detail_url(pg.url):
            edit_url = pg.url
        else:
            listing.search(name)
            pg.wait_for_timeout(1000)
            edit_url = listing.open_event(name)

        _update_name(name)
        log.info("[PencilEvent] Created '%s' -> %s", name, edit_url)
        yield {"name": name, "url": edit_url}
    except Exception as exc:
        log.error("[PencilEvent] Creation failed: %s", exc)
        _update_name(name)
        yield {"name": name, "url": ""}
    finally:
        pg.close()
        ctx.close()


@pytest.fixture(scope="module")
def excel():
    if not EXCEL_FILE.exists():
        log.warning("Excel file not found – pencil edit results skipped")
        yield None
        return
    yield ExcelHandler(str(EXCEL_FILE))


# ── Tests ──────────────────────────────────────────────────────────────────────

class TestEventPencilEdit:
    """EVT_PEN_001 – EVT_PEN_010 : inline edit modal via pencil button."""

    def test_EVT_PEN_001_pencil_opens_modal(
        self, page: Page, pencil_event: dict, excel, report
    ):
        """Clicking the pencil (BTN[0]) should open a dialog; URL stays at listing."""
        tc, tname = "EVT_PEN_001", "pencil_opens_modal"
        t0 = time.time()
        try:
            assert pencil_event.get("name"), "pencil_event not created"
            form = _open_pencil_modal(page)
            assert form.is_modal_open(), "Edit modal did not open after pencil click"
            assert "/apps/Events" in page.url, "URL should remain at /apps/Events listing"
            _record(excel, report, tc, tname, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS – modal open; URL=%s", tc, page.url)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, tname, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_PEN_002_modal_pre_fills_event_name(
        self, page: Page, pencil_event: dict, excel, report
    ):
        """Edit modal must pre-fill the current event name."""
        tc, tname = "EVT_PEN_002", "modal_pre_fills_event_name"
        t0 = time.time()
        try:
            assert pencil_event.get("name"), "pencil_event not created"
            form = _open_pencil_modal(page)
            stored = form.get_event_name()
            assert stored, "Event Name field is empty in edit modal"
            _record(excel, report, tc, tname, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS – pre-filled name: '%s'", tc, stored)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, tname, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_PEN_003_edit_event_name_and_save(
        self, page: Page, pencil_event: dict, excel, report
    ):
        """Editing the event name in the pencil modal and saving should succeed."""
        tc, tname = "EVT_PEN_003", "edit_event_name_and_save"
        t0 = time.time()
        new_name = _unique("PenName")
        try:
            assert pencil_event.get("name"), "pencil_event not created"
            form = _open_pencil_modal(page)
            form.fill_event_name(new_name)
            form.click_save()
            page.wait_for_timeout(1000)
            saved = form.verify_success_toast(timeout=10000)
            assert saved, "No success notification after saving renamed event via pencil modal"
            _update_name(new_name)
            _record(excel, report, tc, tname, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS – renamed to '%s'", tc, new_name)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, tname, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_PEN_004_edit_start_date_and_save(
        self, page: Page, pencil_event: dict, excel, report
    ):
        """Changing Start Date & Time in the pencil modal should save successfully."""
        tc, tname = "EVT_PEN_004", "edit_start_date_and_save"
        t0 = time.time()
        try:
            assert pencil_event.get("name"), "pencil_event not created"
            form = _open_pencil_modal(page)
            form.fill_start_datetime(START_DATE, START_TIME)
            form.click_save()
            page.wait_for_timeout(1000)
            saved = form.verify_success_toast(timeout=10000)
            assert saved, f"No success after updating Start Date to {START_DATE}"
            _record(excel, report, tc, tname, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS – start date -> %s %s", tc, START_DATE, START_TIME)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, tname, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_PEN_005_edit_end_date_and_save(
        self, page: Page, pencil_event: dict, excel, report
    ):
        """Changing End Date & Time in the pencil modal should save successfully."""
        tc, tname = "EVT_PEN_005", "edit_end_date_and_save"
        t0 = time.time()
        try:
            assert pencil_event.get("name"), "pencil_event not created"
            form = _open_pencil_modal(page)
            form.fill_end_datetime(END_DATE, END_TIME)
            form.click_save()
            page.wait_for_timeout(1000)
            saved = form.verify_success_toast(timeout=10000)
            assert saved, f"No success after updating End Date to {END_DATE}"
            _record(excel, report, tc, tname, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS – end date -> %s %s", tc, END_DATE, END_TIME)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, tname, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_PEN_006_edit_level_and_save(
        self, page: Page, pencil_event: dict, excel, report
    ):
        """Changing Level of Event in the pencil modal should save successfully."""
        tc, tname = "EVT_PEN_006", "edit_level_and_save"
        t0 = time.time()
        try:
            assert pencil_event.get("name"), "pencil_event not created"
            form = _open_pencil_modal(page)
            form.select_level(LEVEL_INTERNATIONAL)
            form.click_save()
            page.wait_for_timeout(1000)
            saved = form.verify_success_toast(timeout=10000)
            assert saved, f"No success after changing Level to '{LEVEL_INTERNATIONAL}'"
            _record(excel, report, tc, tname, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS – Level -> '%s'", tc, LEVEL_INTERNATIONAL)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, tname, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_PEN_007_edit_mode_online_and_save(
        self, page: Page, pencil_event: dict, excel, report
    ):
        """Changing Mode to Online in the pencil modal should save successfully."""
        tc, tname = "EVT_PEN_007", "edit_mode_online_and_save"
        t0 = time.time()
        try:
            assert pencil_event.get("name"), "pencil_event not created"
            form = _open_pencil_modal(page)
            form.select_mode(MODE_ONLINE)
            page.wait_for_timeout(500)
            _fill_mode_details(page, MODE_ONLINE)
            form.click_save()
            page.wait_for_timeout(1000)
            saved = form.verify_success_toast(timeout=10000)
            assert saved, f"No success after changing Mode to '{MODE_ONLINE}'"
            _record(excel, report, tc, tname, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS – Mode -> '%s'", tc, MODE_ONLINE)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, tname, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_PEN_008_edit_mode_hybrid_and_save(
        self, page: Page, pencil_event: dict, excel, report
    ):
        """Changing Mode to Hybrid in the pencil modal should save successfully."""
        tc, tname = "EVT_PEN_008", "edit_mode_hybrid_and_save"
        t0 = time.time()
        try:
            assert pencil_event.get("name"), "pencil_event not created"
            form = _open_pencil_modal(page)
            form.select_mode(MODE_HYBRID)
            page.wait_for_timeout(500)
            _fill_mode_details(page, MODE_HYBRID)
            form.click_save()
            page.wait_for_timeout(1000)
            saved = form.verify_success_toast(timeout=10000)
            assert saved, f"No success after changing Mode to '{MODE_HYBRID}'"
            _record(excel, report, tc, tname, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS – Mode -> '%s'", tc, MODE_HYBRID)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, tname, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_PEN_009_edit_type_of_conduction_and_save(
        self, page: Page, pencil_event: dict, excel, report
    ):
        """Changing Type of Conduction in the pencil modal should save successfully."""
        tc, tname = "EVT_PEN_009", "edit_type_of_conduction_and_save"
        t0 = time.time()
        try:
            assert pencil_event.get("name"), "pencil_event not created"
            form = _open_pencil_modal(page)
            form.select_type(TYPE_CONFERENCE)
            form.click_save()
            page.wait_for_timeout(1000)
            saved = form.verify_success_toast(timeout=10000)
            assert saved, f"No success after changing Type to '{TYPE_CONFERENCE}'"
            _record(excel, report, tc, tname, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS – Type -> '%s'", tc, TYPE_CONFERENCE)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, tname, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    def test_EVT_PEN_010_edit_all_fields_and_save(
        self, page: Page, pencil_event: dict, excel, report
    ):
        """Edit name, dates, level, mode (Offline), and type together and save."""
        tc, tname = "EVT_PEN_010", "edit_all_fields_and_save"
        t0 = time.time()
        new_name = _unique("PenAll")
        try:
            assert pencil_event.get("name"), "pencil_event not created"
            form = _open_pencil_modal(page)
            form.fill_event_name(new_name)
            form.fill_start_datetime("05/09/2025", "08:00 AM")
            form.fill_end_datetime("07/09/2025", "05:00 PM")
            form.select_level(LEVEL_NATIONAL)
            form.select_mode(MODE_OFFLINE)
            page.wait_for_timeout(300)
            form.select_type(TYPE_SEMINAR)
            form.click_save()
            page.wait_for_timeout(1000)
            saved = form.verify_success_toast(timeout=12000)
            assert saved, "No success after editing all fields via pencil modal"
            _update_name(new_name)
            _record(excel, report, tc, tname, "PASS", exec_time=time.time() - t0)
            log.info("[%s] PASS – all fields saved; name -> '%s'", tc, new_name)
        except Exception as exc:
            ss = capture_on_error(page, tc, exc)
            _record(excel, report, tc, tname, "FAIL", str(exc),
                    exec_time=time.time() - t0, screenshot=str(ss or ""))
            log.error("[%s] FAIL – %s", tc, exc)
            raise
