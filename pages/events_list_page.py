"""Events listing / Manage Events page POM.

Action column button layout (3 buttons per row):
  BTN[0]  Pencil / Edit modal   – opens basic edit modal (name, dates, level…)
  BTN[1]  Trash  / Delete       – deletes the event (red icon)
  BTN[2]  Right Arrow / Navigate – navigates to the full multi-tab edit page
                                   URL changes to /apps/Events/{24-char-id}
"""
import re

from playwright.sync_api import Page, TimeoutError as PWTimeout

from configs.settings import (
    EVENTS_URL, TIMEOUT_DEFAULT, TIMEOUT_LONG, TIMEOUT_NETWORK,
)
from utils.helpers import wait_for_loader_gone
from utils.logger import get_logger

log = get_logger(__name__)

_LISTING_BASE = EVENTS_URL.rstrip('/')


def _is_detail_url(url: str) -> bool:
    """Return True when url is an event detail/edit page, not the listing."""
    stripped = url.split('?')[0].split('#')[0].rstrip('/')
    if stripped == _LISTING_BASE:
        return False
    # Match /Events/<any-non-empty-path-segment>
    return bool(re.search(r'/Events/[^/?#\s]+', url))


class EventsListPage:
    """Manage Events page: listing, search, and action-button navigation."""

    def __init__(self, page: Page):
        self.page = page

    # ── Navigation ───────────────────────────────────────────────────────────────

    def go_to(self) -> None:
        self.page.goto(EVENTS_URL, wait_until="load", timeout=TIMEOUT_LONG)
        self._wait_for_events_app()

    def _wait_for_events_app(self) -> None:
        self.page.wait_for_url(re.compile(r".*/apps/Events.*"), timeout=TIMEOUT_LONG)
        self.page.get_by_text("Events", exact=False).first.wait_for(
            state="visible", timeout=TIMEOUT_DEFAULT
        )

    def click_manage_events(self) -> None:
        link = self.page.get_by_text(re.compile(r"Manage\s*Events?", re.I), exact=False)
        link.first.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        link.first.hover()
        self.page.wait_for_timeout(300)
        link.first.click()
        self.page.wait_for_load_state("networkidle", timeout=TIMEOUT_NETWORK)
        wait_for_loader_gone(self.page)
        log.debug("Navigated to Manage Events")

    def navigate_to_manage_events(self) -> None:
        self.go_to()
        self.click_manage_events()

    # ── Add New Event ─────────────────────────────────────────────────────────────

    def click_add_new_event(self) -> None:
        btn = self.page.get_by_role(
            "button", name=re.compile(r"Add\s*New\s*Event|Add\s*Event", re.I)
        ).first
        btn.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        btn.hover()
        self.page.wait_for_timeout(400)
        btn.click()
        self.page.get_by_role("dialog").wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        log.debug("Add New Event modal opened")

    # ── Row helpers ───────────────────────────────────────────────────────────────

    def find_event_row(self, event_name: str):
        return self.page.locator(
            f"tr:has-text('{event_name}'), "
            f"[class*='row']:has-text('{event_name}'), "
            f"[class*='card']:has-text('{event_name}')"
        ).first

    def _row_buttons(self, event_name: str):
        """Return all buttons inside the event row (scoped to the row)."""
        row = self.find_event_row(event_name)
        try:
            row.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        except PWTimeout:
            raise RuntimeError(f"Event '{event_name}' not found in listing")
        row.hover()
        self.page.wait_for_timeout(400)
        return row, row.locator("button")

    # ── Pencil edit (inline row edit, modal, or detail page navigation) ──────────

    def click_pencil_button(self, event_name: str) -> str:
        """Click BTN[0] (pencil) for the given event and detect the outcome.

        Returns:
            "inline"  – the row was converted to an inline edit form
            "modal"   – a Mantine dialog appeared
            "page"    – URL changed to the event detail page
            "unknown" – none of the above detected
        """
        row, btns = self._row_buttons(event_name)
        pencil = btns.first
        pencil.scroll_into_view_if_needed()
        pencil.hover()
        self.page.wait_for_timeout(300)
        pencil.click()
        self.page.wait_for_timeout(800)

        # Check 0: Inline edit — any row now has an Event Name text input
        if self.page.locator("tr:has(input[placeholder='Event Name'])").count() > 0:
            log.info("Pencil opened inline edit for '%s'", event_name)
            return "inline"

        # Check 1: Mantine/ARIA dialog
        for sel in (
            "[role='dialog']:visible",
            "[class*='mantine-Modal-root']:visible",
            "[class*='mantine-Modal-content']:visible",
            "[class*='modal' i][class*='content' i]:visible",
        ):
            if self.page.locator(sel).count() > 0:
                log.info("Pencil opened modal for '%s'", event_name)
                return "modal"

        # Check 2: URL changed to detail page
        if _is_detail_url(self.page.url):
            log.info("Pencil navigated to detail page: %s", self.page.url)
            return "page"

        # Short additional wait and re-check
        self.page.wait_for_timeout(1500)
        if self.page.locator("tr:has(input[placeholder='Event Name'])").count() > 0:
            return "inline"
        for sel in ("[role='dialog']:visible", "[class*='mantine-Modal-root']:visible"):
            if self.page.locator(sel).count() > 0:
                log.info("Pencil opened modal (delayed) for '%s'", event_name)
                return "modal"
        if _is_detail_url(self.page.url):
            return "page"

        log.warning("Pencil click outcome unknown for '%s'", event_name)
        return "unknown"

    # ── Inline edit row helpers ───────────────────────────────────────────────────

    def fill_inline_edit_row(
        self,
        event_name: str,
        new_name: str = "",
        start_iso: str = "",
        end_iso: str = "",
        type_val: str = "",
        level_val: str = "",
        mode_val: str = "",
    ) -> bool:
        """Fill the inline edit row and click the floppy-disk Save button.

        Requires that click_pencil_button() was already called and returned
        "inline".  Date-time strings must be in 'YYYY-MM-DDTHH:MM' format.
        Column order: Event Name | Start DT | End DT | Duration | Type | Level | Mode
        Save button: floppy-disk icon in the Action (last) column.

        Returns True if a success toast appeared OR the row reverted to read mode.
        """
        edit_row = self.page.locator("tr:has(input[placeholder='Event Name'])").first
        try:
            edit_row.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        except PWTimeout:
            raise RuntimeError("Inline edit row not found")

        # Event Name
        if new_name:
            name_inp = edit_row.locator("input[placeholder='Event Name']").first
            name_inp.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
            name_inp.click()
            name_inp.fill("")
            name_inp.type(new_name, delay=50)
            self.page.wait_for_timeout(300)
            log.debug("Inline name filled: %s", new_name)

        # Start datetime-local  (YYYY-MM-DDTHH:MM)
        if start_iso:
            start_inp = edit_row.locator("input[type='datetime-local']").nth(0)
            start_inp.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
            start_inp.fill(start_iso)
            self.page.wait_for_timeout(200)

        # End datetime-local
        if end_iso:
            end_inp = edit_row.locator("input[type='datetime-local']").nth(1)
            end_inp.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
            end_inp.fill(end_iso)
            self.page.wait_for_timeout(200)

        # Type of Conduction – 1st Mantine search input in row
        if type_val:
            self._inline_select(edit_row.locator("input[type='search']").nth(0), type_val)

        # Level of Event – 2nd Mantine search input
        if level_val:
            self._inline_select(edit_row.locator("input[type='search']").nth(1), level_val)

        # Mode of Conduction – 3rd Mantine search input
        if mode_val:
            self._inline_select(edit_row.locator("input[type='search']").nth(2), mode_val)

        # Save — the only button in the last (Action) td of the edit row
        save_btn = edit_row.locator("button").last
        save_btn.scroll_into_view_if_needed()
        save_btn.hover()
        self.page.wait_for_timeout(300)
        save_btn.click()
        self.page.wait_for_timeout(1000)
        log.info("Inline edit save clicked (new_name='%s')", new_name or event_name)

        return self.verify_inline_edit_success()

    def _inline_select(self, inp_locator, value: str) -> None:
        """Open a Mantine Select dropdown inside an inline edit row and pick value."""
        inp_locator.scroll_into_view_if_needed()
        inp_locator.click()
        self.page.wait_for_timeout(500)

        listbox = self.page.get_by_role("listbox")
        if listbox.count() == 0:
            listbox = self.page.locator(
                '[class*="mantine-Select-dropdown"], [class*="mantine-Combobox-dropdown"]'
            ).first
        try:
            listbox.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        except PWTimeout:
            log.warning("Listbox not visible for inline select '%s'", value)
            return

        option = listbox.get_by_role("option", name=re.compile(f"^{re.escape(value)}$", re.I))
        if option.count() == 0:
            option = listbox.get_by_text(value, exact=True)
        if option.count() == 0:
            option = listbox.locator(
                f'[class*="mantine-"][class*="option"]:has-text("{value}"), '
                f'li:has-text("{value}")'
            )
        option.first.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        option.first.hover()
        self.page.wait_for_timeout(200)
        option.first.click()
        self.page.wait_for_timeout(400)
        log.debug("Inline selected '%s'", value)

    def verify_inline_edit_success(self, timeout: int = 8000) -> bool:
        """Return True if a success toast appeared or the edit row reverted."""
        checks = [
            self.page.get_by_role("alert").filter(
                has_text=re.compile(r"success|saved|updated", re.I)
            ),
            self.page.locator("[class*='mantine-Notification']").filter(
                has_text=re.compile(r"success|saved|updated", re.I)
            ),
            self.page.get_by_text(
                re.compile(r"saved.*success|updated.*success|event.*updated|event.*saved", re.I)
            ),
        ]
        for loc in checks:
            try:
                loc.first.wait_for(state="visible", timeout=timeout // 3)
                return True
            except PWTimeout:
                continue
        # Fallback: edit row is gone → save completed without a toast
        try:
            self.page.wait_for_function(
                "() => document.querySelectorAll('input[placeholder=\"Event Name\"]').length === 0",
                timeout=timeout,
            )
            log.info("Inline edit row reverted — save likely successful")
            return True
        except PWTimeout:
            pass
        return False

    def click_edit_modal(self, event_name: str) -> None:
        """Click the pencil/edit button; wait for modal OR detail page navigation.

        This method succeeds if EITHER a dialog appears OR the URL changes to a
        detail page – both are valid outcomes of clicking BTN[0].
        Raises RuntimeError only if neither happens within the timeout.
        """
        outcome = self.click_pencil_button(event_name)
        if outcome == "unknown":
            raise RuntimeError(
                f"Pencil click did not open a modal or navigate for '{event_name}'"
            )
        log.info("Edit modal/page opened (%s) for '%s'", outcome, event_name)

    # ── Navigate to full multi-tab edit page ──────────────────────────────────────

    def open_event(self, event_name: str) -> str:
        """Click the right-arrow button → navigate to full event detail page.

        Returns the resulting URL (/apps/Events/<id>).

        Navigation order tried:
          1. Button with FontAwesome arrow SVG (viewBox 0 0 448 512) – the definitive match.
          2. Last visible button in the row (right arrow is always last).
          3. Brute-force: try each button, verify URL changed to detail page.
        """
        # Strategy 0: already on detail page (e.g., right after form save)
        if _is_detail_url(self.page.url):
            log.info("Already on detail page: %s", self.page.url)
            return self.page.url

        row, btns = self._row_buttons(event_name)

        # ── Strategy 1: FontAwesome arrow SVG (viewBox 0 0 448 512) ─────────────
        arrow_btn = row.locator("button:visible:has(svg[viewBox='0 0 448 512'])")
        if arrow_btn.count() == 0:
            # Slightly different viewBox format (spaces)
            arrow_btn = row.locator("button:visible").filter(
                has=self.page.locator("svg").filter(
                    has_text=re.compile(r"")  # any SVG
                )
            )
            # Fall back to checking all SVGs by evaluating the DOM
            try:
                arrow_idx = row.evaluate("""el => {
                    var btns = el.querySelectorAll('button');
                    for (var i=0; i<btns.length; i++) {
                        var svg = btns[i].querySelector('svg');
                        if (svg && svg.getAttribute('viewBox') === '0 0 448 512') return i;
                    }
                    return -1;
                }""")
                if arrow_idx >= 0:
                    arrow_btn = btns.nth(int(arrow_idx))
                else:
                    arrow_btn = None
            except Exception:
                arrow_btn = None

        if arrow_btn is not None:
            try:
                target = arrow_btn if hasattr(arrow_btn, 'click') else None
                if target is None and isinstance(arrow_btn, int):
                    target = btns.nth(arrow_btn)
                if target and target.count() > 0 and target.first.is_visible(timeout=1500):
                    target.first.scroll_into_view_if_needed()
                    target.first.hover()
                    self.page.wait_for_timeout(300)
                    target.first.click()
                    self.page.wait_for_load_state("networkidle", timeout=TIMEOUT_NETWORK)
                    if _is_detail_url(self.page.url):
                        log.info("S1 arrow btn '%s' -> %s", event_name, self.page.url)
                        return self.page.url
            except Exception:
                pass

        # ── Strategy 2: JS evaluate – find arrow button index ───────────────────
        try:
            arrow_idx = row.evaluate("""el => {
                var btns = el.querySelectorAll('button');
                for (var i=0; i<btns.length; i++) {
                    var svg = btns[i].querySelector('svg');
                    if (svg) {
                        var vb = svg.getAttribute('viewBox') || '';
                        if (vb.indexOf('448') !== -1 || vb.indexOf('512') !== -1) return i;
                    }
                }
                return btns.length > 0 ? btns.length - 1 : -1;
            }""")
            if arrow_idx >= 0:
                nav = btns.nth(int(arrow_idx))
                nav.scroll_into_view_if_needed()
                nav.hover()
                self.page.wait_for_timeout(300)
                nav.click()
                self.page.wait_for_load_state("networkidle", timeout=TIMEOUT_NETWORK)
                if _is_detail_url(self.page.url):
                    log.info("S2 JS arrow[%d] '%s' -> %s", arrow_idx, event_name, self.page.url)
                    return self.page.url
        except Exception:
            pass

        # ── Strategy 3: last visible button in row (right arrow is always last) ──
        n = btns.count()
        if n > 0:
            last_btn = btns.nth(n - 1)
            try:
                last_btn.scroll_into_view_if_needed()
                last_btn.hover()
                self.page.wait_for_timeout(300)
                last_btn.click()
                self.page.wait_for_load_state("networkidle", timeout=TIMEOUT_NETWORK)
                if _is_detail_url(self.page.url):
                    log.info("S3 last btn '%s' -> %s", event_name, self.page.url)
                    return self.page.url
                if self.page.url != _LISTING_BASE:
                    self.page.go_back(wait_until="networkidle", timeout=TIMEOUT_NETWORK)
                    wait_for_loader_gone(self.page)
            except Exception:
                pass

        # ── Strategy 4: brute-force each button, skip first (pencil=modal) ───────
        # Try from last to first; stop at first that navigates to detail URL.
        row = self.find_event_row(event_name)
        all_btns = row.locator("button:visible")
        count = all_btns.count()
        for i in range(count - 1, -1, -1):
            try:
                btn = all_btns.nth(i)
                btn.scroll_into_view_if_needed()
                btn.hover()
                self.page.wait_for_timeout(200)
                btn.click()
                self.page.wait_for_load_state("networkidle", timeout=TIMEOUT_NETWORK)
                new_url = self.page.url
                if _is_detail_url(new_url):
                    log.info("S4 btn[%d] '%s' -> %s", i, event_name, new_url)
                    return new_url
                # Close any modal that opened
                if self.page.get_by_role("dialog").count() > 0:
                    self.page.keyboard.press("Escape")
                    self.page.wait_for_timeout(400)
                elif new_url != _LISTING_BASE:
                    self.page.go_back(wait_until="networkidle", timeout=TIMEOUT_NETWORK)
                    wait_for_loader_gone(self.page)
                    row = self.find_event_row(event_name)
                    all_btns = row.locator("button:visible")
            except Exception:
                pass

        raise RuntimeError(
            f"All strategies failed to navigate to event detail for '{event_name}'"
        )

    # ── Delete ────────────────────────────────────────────────────────────────────

    def click_delete(self, event_name: str) -> None:
        """Click the delete (trash/red) button for event_name."""
        row, btns = self._row_buttons(event_name)
        n = btns.count()
        delete_idx = 1 if n >= 3 else 0
        trash = btns.nth(delete_idx)
        trash.scroll_into_view_if_needed()
        trash.hover()
        self.page.wait_for_timeout(200)
        trash.click()
        log.info("Delete clicked for '%s'", event_name)

    def confirm_delete_dialog(self) -> bool:
        """Confirm the delete action in the confirmation modal/dialog.

        Returns True if a confirm button was found and clicked.
        """
        try:
            dialog = self.page.get_by_role("dialog")
            dialog.wait_for(state="visible", timeout=8000)
        except PWTimeout:
            log.warning("No delete confirmation dialog appeared")
            return False

        # Try common confirm button labels
        confirm = dialog.get_by_role(
            "button", name=re.compile(r"^(delete|confirm|yes|ok|remove)$", re.I)
        )
        if confirm.count() == 0:
            confirm = dialog.get_by_role("button").filter(
                has_text=re.compile(r"delete|confirm|yes|ok|remove", re.I)
            )
        if confirm.count() == 0:
            # Last resort: any red/danger button in the dialog
            confirm = dialog.locator(
                "[class*='danger'], [class*='error'], [class*='red'], "
                "button[class*='delete' i], button[class*='confirm' i]"
            )

        if confirm.count() == 0:
            log.warning("Delete confirm button not found in dialog")
            return False

        confirm.first.scroll_into_view_if_needed()
        confirm.first.hover()
        self.page.wait_for_timeout(300)
        confirm.first.click()
        self.page.wait_for_timeout(500)
        log.info("Delete confirmed in dialog")
        return True

    def verify_delete_success(self, timeout: int = 8000) -> bool:
        """Return True if a success/delete notification appears after deletion."""
        checks = [
            self.page.get_by_role("alert").filter(
                has_text=re.compile(r"delet|remov|success", re.I)
            ),
            self.page.locator("[class*='mantine-Notification']").filter(
                has_text=re.compile(r"delet|remov|success", re.I)
            ),
            self.page.get_by_text(
                re.compile(r"deleted.*success|event.*delet|removed", re.I)
            ),
        ]
        for loc in checks:
            try:
                loc.first.wait_for(state="visible", timeout=timeout)
                return True
            except PWTimeout:
                continue
        return False

    def delete_event(self, event_name: str) -> bool:
        """Full delete flow: click trash → confirm in modal → return True on success toast."""
        self.click_delete(event_name)
        self.page.wait_for_timeout(600)
        self.confirm_delete_dialog()
        self.page.wait_for_load_state("networkidle", timeout=TIMEOUT_NETWORK)
        success = self.verify_delete_success(timeout=8000)
        if success:
            log.info("Event '%s' deleted successfully", event_name)
        else:
            log.warning("No success toast after deleting '%s'", event_name)
        return success

    # ── Search / filter ───────────────────────────────────────────────────────────

    def search(self, query: str) -> None:
        box = self.page.get_by_placeholder(re.compile(r"Search", re.I)).first
        if box.is_visible(timeout=3000):
            box.fill("")
            box.type(query, delay=50)
            box.press("Enter")
            self.page.wait_for_load_state("networkidle", timeout=TIMEOUT_NETWORK)
            wait_for_loader_gone(self.page)

    def is_event_visible(self, event_name: str) -> bool:
        return self.page.get_by_text(event_name, exact=False).count() > 0

    def wait_for_listing_load(self, timeout: int = None) -> bool:
        timeout = timeout or TIMEOUT_NETWORK
        try:
            self.page.wait_for_load_state("networkidle", timeout=timeout)
            wait_for_loader_gone(self.page)
            return True
        except PWTimeout:
            return False
