"""Core end-to-end flow tests – FLOW_001 to FLOW_005.

Sequence (runs in order, all on the same module-scoped page):

  FLOW_001  Navigate to Events via app grid
  FLOW_002  Create new event, verify in listing
  FLOW_003  Edit event via pencil icon (name, dates, level, mode, type)
  FLOW_004  Delete event via trash icon + confirm in modal
  FLOW_005  Verify event has been removed from listing

Design principles:
  - ONE login for the entire session (auth_state fixture).
  - ONE persistent page shared across all flow tests (module scope).
  - State shared via module-level _flow dict.
  - If a step fails, subsequent steps skip gracefully.
  - Auto-screenshot + Excel report on any failure.
"""
import re
import time
from datetime import datetime
from typing import Optional

import pytest
from playwright.sync_api import Browser, Page, TimeoutError as PWTimeout

from configs import settings
from configs.settings import TIMEOUT_DEFAULT, TIMEOUT_LONG, TIMEOUT_NETWORK
from pages.dashboard_page import DashboardPage
from pages.event_category_page import EventCategoryPage
from pages.event_form_page import EventFormPage
from pages.events_list_page import EventsListPage, _is_detail_url
from utils.helpers import wait_for_loader_gone
from utils.logger import get_logger
from utils.report_manager import ReportManager
from utils.screenshot_helper import capture, capture_on_error

log = get_logger(__name__)

MODULE = "Core Flow"

# ── Shared state ──────────────────────────────────────────────────────────────
_flow: dict = {
    "event_name":   "",   # name after creation
    "edited_name":  "",   # name after edit
}

# ── Test data ──────────────────────────────────────────────────────────────────
_CREATE_START_DATE = "15/07/2025"
_CREATE_START_TIME = "09:00 AM"
_CREATE_END_DATE   = "17/07/2025"
_CREATE_END_TIME   = "05:00 PM"
_CREATE_LEVEL      = "National"
_CREATE_MODE       = "Offline"
_CREATE_TYPE       = "Workshop"

_EDIT_START_DATE   = "20/08/2025"
_EDIT_START_TIME   = "10:00 AM"
_EDIT_END_DATE     = "22/08/2025"
_EDIT_END_TIME     = "06:00 PM"
_EDIT_LEVEL        = "International"
_EDIT_MODE         = "Online"
_EDIT_TYPE         = "Conference"


def _unique(base: str) -> str:
    return f"{base}_{datetime.now().strftime('%m%d%H%M%S')}"


# ── Module-scoped page fixture ─────────────────────────────────────────────────

@pytest.fixture(scope="module")
def flow_page(browser: Browser, auth_state: str) -> Page:
    """One authenticated page shared by all flow tests in this module."""
    ctx = browser.new_context(
        storage_state=auth_state,
        no_viewport=True,
    )
    pg = ctx.new_page()
    # Attach console error listener
    pg.on("console", lambda msg: log.warning("[console] %s", msg.text)
          if msg.type == "error" else None)
    yield pg
    pg.close()
    ctx.close()


# ── Record helper ──────────────────────────────────────────────────────────────

def _record(
    rm: Optional[ReportManager],
    tc: str,
    status: str,
    action: str = "",
    expected: str = "",
    actual: str = "",
    failure: str = "",
    exec_time: float = 0.0,
    screenshot: str = "",
) -> None:
    if rm:
        rm.write(
            tc_id=tc,
            module=MODULE,
            test_name=tc,
            status=status,
            failure_reason=failure,
            exec_time=exec_time,
            screenshot_path=screenshot,
            action=action,
            expected=expected,
            actual=actual,
        )


# ── Tests ──────────────────────────────────────────────────────────────────────

class TestCoreFlow:
    """Complete login → grid nav → create → edit → delete flow."""

    # ── FLOW_001 ──────────────────────────────────────────────────────────────

    def test_FLOW_001_navigate_to_events_via_app_grid(
        self, flow_page: Page, report: ReportManager
    ):
        """Open the app-grid drawer, click Events, navigate to Manage Events."""
        tc = "FLOW_001"
        action   = "Open app grid → click Events tile → click Manage Events"
        expected = "Events listing page loads at /apps/Events"
        t0 = time.time()
        try:
            dashboard = DashboardPage(flow_page)
            listing   = EventsListPage(flow_page)

            # Navigate to dashboard first
            dashboard.go_to_dashboard()
            flow_page.wait_for_timeout(1000)

            # Open grid and click Events
            dashboard.navigate_to_events()
            flow_page.wait_for_timeout(800)

            # Click Manage Events
            listing.click_manage_events()
            wait_for_loader_gone(flow_page)

            actual_url = flow_page.url
            assert "/apps/Events" in actual_url, \
                f"Expected /apps/Events in URL, got: {actual_url}"

            _record(report, tc, "PASS", action, expected,
                    f"Navigated to: {actual_url}", exec_time=time.time() - t0)
            log.info("[%s] PASS – URL: %s", tc, actual_url)

        except Exception as exc:
            ss = capture_on_error(flow_page, tc, exc)
            _record(report, tc, "FAIL", action, expected, "",
                    str(exc), time.time() - t0, str(ss or ""))
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    # ── FLOW_002 ──────────────────────────────────────────────────────────────

    def test_FLOW_002_create_event_and_verify_in_listing(
        self, flow_page: Page, report: ReportManager
    ):
        """Create a new event and verify it appears in the events listing."""
        tc = "FLOW_002"
        action   = "Click Add New Event → fill all fields → save"
        expected = "Event appears in listing with correct name"
        t0 = time.time()
        event_name = _unique("AutoEvent")
        try:
            listing = EventsListPage(flow_page)
            form    = EventFormPage(flow_page)

            listing.click_add_new_event()
            form.fill_event_name(event_name)
            form.fill_start_datetime(_CREATE_START_DATE, _CREATE_START_TIME)
            form.fill_end_datetime(_CREATE_END_DATE, _CREATE_END_TIME)
            form.select_level(_CREATE_LEVEL)
            form.select_mode(_CREATE_MODE)
            form.select_type(_CREATE_TYPE)
            form.click_save()

            closed  = form.wait_for_modal_close(timeout=15000)
            success = form.verify_success_toast(timeout=8000)
            assert closed or success, "Modal not closed and no success toast after save"

            # Verify event appears in listing
            flow_page.wait_for_timeout(1500)
            listing.search(event_name)
            flow_page.wait_for_timeout(800)
            visible = listing.is_event_visible(event_name)
            assert visible, f"Event '{event_name}' not visible in listing after creation"

            _flow["event_name"] = event_name
            _record(report, tc, "PASS", action, expected,
                    f"Created and found '{event_name}'", exec_time=time.time() - t0)
            log.info("[%s] PASS – created '%s'", tc, event_name)

        except Exception as exc:
            ss = capture_on_error(flow_page, tc, exc)
            _record(report, tc, "FAIL", action, expected, "",
                    str(exc), time.time() - t0, str(ss or ""))
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    # ── FLOW_003 ──────────────────────────────────────────────────────────────

    def test_FLOW_003_edit_event_via_pencil_action(
        self, flow_page: Page, report: ReportManager
    ):
        """Edit the created event via the pencil icon in the Action column.

        Handles two outcomes of the pencil click:
          'modal'  – Mantine inline-edit dialog opened (EventFormPage)
          'page'   – browser navigated to the event detail page (EventCategoryPage)
        """
        tc = "FLOW_003"
        action   = ("Find event → click pencil icon → edit name/dates/level/"
                    "mode/type → save")
        expected = "Success toast appears; updated values visible in listing"
        t0 = time.time()

        event_name = _flow.get("event_name", "")
        if not event_name:
            pytest.skip("FLOW_002 did not create an event – skipping edit")

        edited_name = _unique("EditedEvent")
        try:
            listing = EventsListPage(flow_page)

            # Navigate to listing and search for the event
            listing.navigate_to_manage_events()
            listing.search(event_name)
            flow_page.wait_for_timeout(800)

            # Click pencil and detect what happened
            outcome = listing.click_pencil_button(event_name)
            log.info("[%s] Pencil outcome: %s", tc, outcome)

            success = False

            # ── A: Inline edit row ───────────────────────────────────────────
            if outcome == "inline":
                # Convert DD/MM/YYYY + AM/PM time to datetime-local ISO format
                start_iso = "{}T{}".format(
                    EventFormPage._iso_date(_EDIT_START_DATE),
                    EventFormPage._to_24h(_EDIT_START_TIME),
                )
                end_iso = "{}T{}".format(
                    EventFormPage._iso_date(_EDIT_END_DATE),
                    EventFormPage._to_24h(_EDIT_END_TIME),
                )
                success = listing.fill_inline_edit_row(
                    event_name=event_name,
                    new_name=edited_name,
                    start_iso=start_iso,
                    end_iso=end_iso,
                    type_val=_EDIT_TYPE,
                    level_val=_EDIT_LEVEL,
                    mode_val=_EDIT_MODE,
                )

            # ── B: Modal opened ──────────────────────────────────────────────
            elif outcome == "modal":
                form = EventFormPage(flow_page)
                form.wait_for_modal()
                form.fill_event_name(edited_name)
                form.fill_start_datetime(_EDIT_START_DATE, _EDIT_START_TIME)
                form.fill_end_datetime(_EDIT_END_DATE, _EDIT_END_TIME)
                form.select_level(_EDIT_LEVEL)
                form.select_mode(_EDIT_MODE)
                flow_page.wait_for_timeout(300)
                form.select_type(_EDIT_TYPE)
                form.click_save()
                flow_page.wait_for_timeout(800)
                success = form.verify_success_toast(timeout=10000)
                form.wait_for_modal_close(timeout=8000)

            # ── C: Navigated to detail page ──────────────────────────────────
            elif outcome in ("page", "unknown"):
                if not _is_detail_url(flow_page.url):
                    listing.navigate_to_manage_events()
                    listing.search(event_name)
                    flow_page.wait_for_timeout(800)
                    listing.open_event(event_name)

                cat = EventCategoryPage(flow_page)
                cat.go_to_details_tab()
                flow_page.wait_for_timeout(500)
                cat.fill_event_name(edited_name)
                cat.fill_start_datetime(_EDIT_START_DATE, _EDIT_START_TIME)
                cat.fill_end_datetime(_EDIT_END_DATE, _EDIT_END_TIME)
                cat.select_level(_EDIT_LEVEL)
                cat.select_mode(_EDIT_MODE)
                flow_page.wait_for_timeout(300)
                cat.select_type(_EDIT_TYPE)
                cat.save_event_details()
                flow_page.wait_for_timeout(800)
                success = cat.verify_details_saved(timeout=10000)

            # Screenshot to confirm toast
            capture(flow_page, tc, "edit_success_toast")
            assert success, f"No success notification after editing event (outcome={outcome})"

            # Verify updated name visible in listing
            flow_page.wait_for_timeout(1000)
            listing.navigate_to_manage_events()
            listing.search(edited_name)
            flow_page.wait_for_timeout(800)
            visible = listing.is_event_visible(edited_name)
            assert visible, f"Edited event '{edited_name}' not visible in listing"

            _flow["edited_name"] = edited_name
            _record(report, tc, "PASS", action, expected,
                    f"Success toast shown (outcome={outcome}); '{edited_name}' in listing",
                    exec_time=time.time() - t0)
            log.info("[%s] PASS – edited to '%s' via %s", tc, edited_name, outcome)

        except Exception as exc:
            ss = capture_on_error(flow_page, tc, exc)
            _record(report, tc, "FAIL", action, expected, "",
                    str(exc), time.time() - t0, str(ss or ""))
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    # ── FLOW_004 ──────────────────────────────────────────────────────────────

    def test_FLOW_004_delete_event_with_confirmation(
        self, flow_page: Page, report: ReportManager
    ):
        """Delete the event via the trash icon; confirm in the modal."""
        tc = "FLOW_004"
        action   = "Find event → click trash icon → confirm in modal"
        expected = "Confirmation modal appears; event deleted; success toast shown"
        t0 = time.time()

        # Use edited name if available, else original name
        event_name = _flow.get("edited_name") or _flow.get("event_name", "")
        if not event_name:
            pytest.skip("No event available for delete – previous steps failed")

        try:
            listing = EventsListPage(flow_page)

            listing.navigate_to_manage_events()
            listing.search(event_name)
            flow_page.wait_for_timeout(800)

            # Click trash icon (BTN[1]) – opens confirmation modal
            listing.click_delete(event_name)
            flow_page.wait_for_timeout(600)

            # Take screenshot of confirmation modal
            capture(flow_page, tc, "delete_confirm_modal")

            # Confirm deletion in the modal
            confirmed = listing.confirm_delete_dialog()
            assert confirmed, "Delete confirmation modal button not found"

            # Verify success toast
            flow_page.wait_for_timeout(500)
            success = listing.verify_delete_success(timeout=8000)
            if not success:
                log.warning("[%s] No delete success toast – checking if event is gone", tc)

            # Take screenshot after deletion
            capture(flow_page, tc, "after_delete")

            _record(report, tc, "PASS", action, expected,
                    "Confirmation shown; event deleted",
                    exec_time=time.time() - t0)
            log.info("[%s] PASS – '%s' deleted", tc, event_name)

        except Exception as exc:
            ss = capture_on_error(flow_page, tc, exc)
            _record(report, tc, "FAIL", action, expected, "",
                    str(exc), time.time() - t0, str(ss or ""))
            log.error("[%s] FAIL – %s", tc, exc)
            raise

    # ── FLOW_005 ──────────────────────────────────────────────────────────────

    def test_FLOW_005_verify_event_removed_from_listing(
        self, flow_page: Page, report: ReportManager
    ):
        """Confirm the deleted event no longer appears in the events listing."""
        tc = "FLOW_005"
        action   = "Search for the deleted event in listing"
        expected = "Event is NOT found in the listing table"
        t0 = time.time()

        event_name = _flow.get("edited_name") or _flow.get("event_name", "")
        if not event_name:
            pytest.skip("No event name tracked – previous steps failed")

        try:
            listing = EventsListPage(flow_page)

            listing.navigate_to_manage_events()
            listing.search(event_name)
            flow_page.wait_for_timeout(1500)

            visible = listing.is_event_visible(event_name)
            assert not visible, \
                f"Event '{event_name}' still visible in listing after deletion"

            # Screenshot confirming empty/no match
            capture(flow_page, tc, "event_not_in_listing")

            _record(report, tc, "PASS", action, expected,
                    f"'{event_name}' not found in listing",
                    exec_time=time.time() - t0)
            log.info("[%s] PASS – '%s' successfully removed", tc, event_name)

        except Exception as exc:
            ss = capture_on_error(flow_page, tc, exc)
            _record(report, tc, "FAIL", action, expected, "",
                    str(exc), time.time() - t0, str(ss or ""))
            log.error("[%s] FAIL – %s", tc, exc)
            raise
