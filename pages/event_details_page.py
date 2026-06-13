"""Event Details tab POM.

URL: /apps/Events/{event_id}  → click "Event Details" tab

Fields on the tab:
  • Venue              – text input
  • Sponsored Agency   – repeatable rows  (agency name + amount)
  • Resource Person    – repeatable rows  (name + designation + affiliation + amount)
  • Brief Description  – ProseMirror / TipTap rich-text editor (contenteditable)
  • Outcome of Event   – Mantine MultiSelect
  • Add Relevant Docs  – file-upload section with '+' row button
  • Geotagged Images   – repeatable rows  (image name + file upload)
  • Save button
"""
import re
from typing import List

from playwright.sync_api import Page, TimeoutError as PWTimeout

from configs.settings import TIMEOUT_DEFAULT, TIMEOUT_LONG, TIMEOUT_NETWORK
from utils.logger import get_logger

log = get_logger(__name__)

TAB_DETAILS = "Event Details"


class EventDetailsPage:
    """Automation for the Event Details tab on an event's edit page."""

    def __init__(self, page: Page):
        self.page = page

    # ── Navigation ───────────────────────────────────────────────────────────────

    def go_to_details_tab(self) -> None:
        """Click the Event Details tab and wait for content to load."""
        tab = self.page.get_by_role("tab", name=TAB_DETAILS, exact=True)
        if tab.count() == 0:
            tab = self.page.get_by_text(TAB_DETAILS, exact=True)
        tab.first.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        tab.first.hover()
        self.page.wait_for_timeout(300)
        tab.first.click()
        self.page.wait_for_load_state("networkidle", timeout=TIMEOUT_NETWORK)
        self.page.wait_for_timeout(400)
        log.debug("Navigated to %s tab", TAB_DETAILS)

    def navigate_to(self, url: str) -> None:
        """Go to the event edit page and open the Event Details tab."""
        self.page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)
        self.go_to_details_tab()

    # ── Venue ─────────────────────────────────────────────────────────────────────

    def fill_venue(self, venue: str) -> None:
        field = self._venue_field()
        field.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        field.click()
        field.fill(venue)
        log.debug("Venue filled: %s", venue)

    def get_venue(self) -> str:
        try:
            return self._venue_field().input_value()
        except Exception:
            return ""

    def is_venue_visible(self) -> bool:
        try:
            return self._venue_field().is_visible(timeout=3000)
        except Exception:
            return False

    def _venue_field(self):
        f = self.page.get_by_label("Venue", exact=True)
        if f.count() == 0:
            f = self.page.get_by_placeholder(
                re.compile(r"Main Auditorium|Zoom\s*-|Venue", re.I)
            )
        return f.first

    # ── Sponsored Agency ──────────────────────────────────────────────────────────

    def fill_sponsored_agency(
        self, agency_name: str, amount: str = "", row_index: int = 0
    ) -> None:
        """Fill the sponsored agency name and optional amount for the given row."""
        agency_inputs = self.page.get_by_placeholder(
            re.compile(r"ABC Corporation|XYZ Foundation", re.I)
        )
        if agency_inputs.count() > row_index:
            inp = agency_inputs.nth(row_index)
            inp.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
            inp.click()
            inp.fill(agency_name)
            log.debug("Sponsored agency[%d] name: %s", row_index, agency_name)

        if amount:
            # Amount placeholder is shared; sponsored amounts come first in DOM
            amount_inputs = self.page.get_by_placeholder(re.compile(r"e\.g\., 50000|50000", re.I))
            if amount_inputs.count() > row_index:
                amt = amount_inputs.nth(row_index)
                amt.click()
                amt.fill(amount)
                log.debug("Sponsored agency[%d] amount: %s", row_index, amount)

    def click_add_sponsored_agency(self) -> None:
        """Click the '+' button that adds a new sponsored agency row."""
        btn = self._section_plus_button("Sponsored Agency", fallback_index=0)
        if btn:
            btn.scroll_into_view_if_needed()
            btn.hover()
            self.page.wait_for_timeout(300)
            btn.click()
            self.page.wait_for_timeout(500)
            log.debug("Added sponsored agency row")
        else:
            log.warning("No '+' button found for Sponsored Agency section")

    def delete_sponsored_agency_row(self, row_index: int = 0) -> None:
        """Delete the sponsored agency row at row_index."""
        agency_inputs = self.page.get_by_placeholder(
            re.compile(r"ABC Corporation|XYZ Foundation", re.I)
        )
        if agency_inputs.count() <= row_index:
            return
        self._click_delete_for_input(agency_inputs.nth(row_index))

    def get_sponsored_row_count(self) -> int:
        return self.page.get_by_placeholder(
            re.compile(r"ABC Corporation|XYZ Foundation", re.I)
        ).count()

    # ── Resource Person ───────────────────────────────────────────────────────────

    def fill_resource_person(
        self,
        name: str,
        designation: str = "",
        affiliation: str = "",
        amount: str = "",
        row_index: int = 0,
    ) -> None:
        """Fill all fields of the resource person row at row_index."""
        name_inputs = self.page.get_by_placeholder(
            re.compile(r"Dr\.?\s*Jane\s*Smith|Jane Smith", re.I)
        )
        if name_inputs.count() > row_index:
            inp = name_inputs.nth(row_index)
            inp.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
            inp.click()
            inp.fill(name)

        if designation:
            desig = self.page.get_by_placeholder(
                re.compile(r"Professor|CEO|Director", re.I)
            )
            if desig.count() > row_index:
                desig.nth(row_index).click()
                desig.nth(row_index).fill(designation)

        if affiliation:
            affil = self.page.get_by_placeholder(
                re.compile(r"ABC University|XYZ Corporation", re.I)
            )
            if affil.count() > row_index:
                affil.nth(row_index).click()
                affil.nth(row_index).fill(affiliation)

        if amount:
            # Resource person amounts are offset after sponsored agency amounts in DOM
            sponsored_count = self.get_sponsored_row_count()
            target_idx = sponsored_count + row_index
            amount_inputs = self.page.get_by_placeholder(
                re.compile(r"e\.g\., 50000|50000", re.I)
            )
            if amount_inputs.count() > target_idx:
                amount_inputs.nth(target_idx).click()
                amount_inputs.nth(target_idx).fill(amount)

        log.debug("Resource person[%d] filled: name=%s", row_index, name)

    def click_add_resource_person(self) -> None:
        """Click the '+' button that adds a new resource person row."""
        btn = self._section_plus_button("Resource Person", fallback_index=1)
        if btn:
            btn.scroll_into_view_if_needed()
            btn.hover()
            self.page.wait_for_timeout(300)
            btn.click()
            self.page.wait_for_timeout(500)
            log.debug("Added resource person row")
        else:
            log.warning("No '+' button found for Resource Person section")

    def delete_resource_person_row(self, row_index: int = 0) -> None:
        """Delete the resource person row at row_index."""
        name_inputs = self.page.get_by_placeholder(
            re.compile(r"Dr\.?\s*Jane\s*Smith|Jane Smith", re.I)
        )
        if name_inputs.count() <= row_index:
            return
        self._click_delete_for_input(name_inputs.nth(row_index))

    def get_resource_person_row_count(self) -> int:
        return self.page.get_by_placeholder(
            re.compile(r"Dr\.?\s*Jane\s*Smith|Jane Smith", re.I)
        ).count()

    # ── Brief Description (ProseMirror / TipTap) ──────────────────────────────────

    def fill_brief_description(self, text: str) -> None:
        """Type text into the rich-text editor."""
        editor = self._description_editor()
        try:
            editor.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
            editor.click()
            self.page.wait_for_timeout(200)
            editor.press("Control+a")
            editor.press("Delete")
            self.page.wait_for_timeout(100)
            editor.type(text, delay=30)
            log.debug("Brief description filled (%d chars)", len(text))
        except Exception as exc:
            log.warning("Brief description fill failed: %s", exc)

    def get_brief_description_text(self) -> str:
        try:
            return self._description_editor().inner_text()
        except Exception:
            return ""

    def is_description_editor_visible(self) -> bool:
        try:
            return self._description_editor().is_visible(timeout=3000)
        except Exception:
            return False

    def _description_editor(self):
        ed = self.page.locator(
            ".ProseMirror, [class*='ProseMirror'], .ql-editor, [class*='ql-editor']"
        )
        if ed.count() == 0:
            ed = self.page.locator('div[contenteditable="true"]')
        return ed.first

    # ── Outcome of Event (MultiSelect) ────────────────────────────────────────────

    def select_outcome(self, outcome: str) -> None:
        """Select a single outcome option from the MultiSelect dropdown."""
        trigger = self.page.get_by_placeholder(re.compile(r"Select outcomes?", re.I))
        if trigger.count() == 0:
            trigger = self.page.get_by_label(
                re.compile(r"Outcome.*Event|Outcome of", re.I), exact=False
            )
        try:
            trigger.first.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
            trigger.first.hover()
            self.page.wait_for_timeout(300)
            trigger.first.click()
            self.page.wait_for_timeout(500)

            opt = self.page.get_by_role(
                "option", name=re.compile(re.escape(outcome), re.I)
            )
            if opt.count() == 0:
                opt = self.page.locator(
                    f'[class*="mantine-Select-option"]:has-text("{outcome}"), '
                    f'[class*="mantine-MultiSelect-option"]:has-text("{outcome}"), '
                    f'[class*="mantine-Combobox-option"]:has-text("{outcome}"), '
                    f'li:has-text("{outcome}")'
                )
            if opt.count() > 0:
                opt.first.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
                opt.first.hover()
                self.page.wait_for_timeout(200)
                opt.first.click()
                self.page.wait_for_timeout(300)
                log.debug("Selected outcome: %s", outcome)
            else:
                log.warning("Outcome '%s' not found in dropdown", outcome)
                self.page.keyboard.press("Escape")
        except Exception as exc:
            log.warning("Could not select outcome '%s': %s", outcome, exc)
            try:
                self.page.keyboard.press("Escape")
            except Exception:
                pass

    def get_outcome_dropdown_options(self) -> List[str]:
        """Open the outcome dropdown and return all option texts."""
        trigger = self.page.get_by_placeholder(re.compile(r"Select outcomes?", re.I))
        if trigger.count() == 0:
            return []
        try:
            trigger.first.click()
            self.page.wait_for_timeout(500)
            opts = self.page.get_by_role("option")
            result = [opts.nth(i).text_content().strip() for i in range(opts.count())]
            self.page.keyboard.press("Escape")
            return [o for o in result if o]
        except Exception:
            return []

    def get_selected_outcomes(self) -> List[str]:
        """Return texts of all selected outcome pills."""
        pills = self.page.locator(
            "[class*='mantine-MultiSelect-pill'], [class*='mantine-Pill-label'], "
            "[class*='mantine-TagsInput-pill']"
        )
        result = []
        for i in range(pills.count()):
            t = pills.nth(i).text_content()
            if t and t.strip():
                result.append(t.strip())
        return result

    def is_outcome_field_visible(self) -> bool:
        trigger = self.page.get_by_placeholder(re.compile(r"Select outcomes?", re.I))
        if trigger.count() == 0:
            trigger = self.page.get_by_label(re.compile(r"Outcome", re.I), exact=False)
        try:
            return trigger.first.is_visible(timeout=3000)
        except Exception:
            return False

    # ── Add Relevant Documents ────────────────────────────────────────────────────

    def is_documents_section_visible(self) -> bool:
        return (
            self.page.get_by_text(re.compile(r"Add Relevant Documents", re.I)).count() > 0
        )

    def click_add_document_row(self) -> None:
        """Click '+' in the Add Relevant Documents section."""
        btns = self._add_row_buttons()
        if btns.count() > 2:
            btns.nth(2).hover()
            self.page.wait_for_timeout(300)
            btns.nth(2).click()
            self.page.wait_for_timeout(500)

    # ── Geotagged Images ──────────────────────────────────────────────────────────

    def is_geotagged_section_visible(self) -> bool:
        return (
            self.page.get_by_text(
                re.compile(r"Add Geotagged Images|Geotagged", re.I)
            ).count() > 0
        )

    def fill_geotagged_image_name(self, name: str, row_index: int = 0) -> None:
        inputs = self.page.get_by_placeholder(re.compile(r"Image name", re.I))
        if inputs.count() > row_index:
            inp = inputs.nth(row_index)
            inp.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
            inp.click()
            inp.fill(name)
            log.debug("Geotagged image name[%d]: %s", row_index, name)

    def click_add_geotagged_image(self) -> None:
        """Click '+' in the Add Geotagged Images section."""
        btns = self._add_row_buttons()
        if btns.count() > 3:
            btns.nth(3).hover()
            self.page.wait_for_timeout(300)
            btns.nth(3).click()
            self.page.wait_for_timeout(500)

    # ── Save ──────────────────────────────────────────────────────────────────────

    def click_save(self) -> None:
        """Click the Save button at the bottom of the Event Details tab."""
        btn = self.page.get_by_role("button", name=re.compile(r"^Save$|^Submit$", re.I))
        if btn.count() == 0:
            btn = self.page.get_by_role(
                "button", name=re.compile(r"Save|Submit|Update", re.I)
            )
        btn = btn.first
        btn.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        btn.scroll_into_view_if_needed()
        btn.hover()
        self.page.wait_for_timeout(400)
        btn.click()
        self.page.wait_for_timeout(1000)
        log.debug("Save clicked on Event Details tab")

    def is_save_button_visible(self) -> bool:
        btn = self.page.get_by_role("button", name=re.compile(r"^Save$|^Submit$", re.I))
        if btn.count() == 0:
            btn = self.page.get_by_role("button", name=re.compile(r"Save|Submit", re.I))
        try:
            return btn.first.is_visible(timeout=3000)
        except Exception:
            return False

    def is_save_button_enabled(self) -> bool:
        btn = self.page.get_by_role("button", name=re.compile(r"^Save$|^Submit$", re.I))
        if btn.count() == 0:
            btn = self.page.get_by_role("button", name=re.compile(r"Save|Submit", re.I))
        try:
            return btn.first.is_enabled()
        except Exception:
            return False

    def verify_save_success(self, timeout: int = 8000) -> bool:
        """Return True if a success notification appears after save."""
        checks = [
            self.page.get_by_role("alert").filter(
                has_text=re.compile(r"success|saved|updated", re.I)
            ),
            self.page.locator(
                "[class*='mantine-Notification'], [class*='toast' i], [class*='snackbar' i]"
            ).filter(has_text=re.compile(r"success|saved|updated", re.I)),
            self.page.get_by_text(re.compile(r"success|saved|updated", re.I)),
        ]
        for loc in checks:
            try:
                loc.first.wait_for(state="visible", timeout=timeout)
                return True
            except PWTimeout:
                continue
        return False

    # ── Validation ────────────────────────────────────────────────────────────────

    def get_validation_errors(self) -> List[str]:
        msgs = []
        for loc in [
            self.page.locator(
                "[class*='mantine-TextInput-error'], [class*='mantine-InputWrapper-error'], "
                "[class*='mantine-Input-error'], [class*='error-message']"
            ),
            self.page.get_by_role("alert").filter(
                has_text=re.compile(r"required|invalid|cannot|must|error", re.I)
            ),
        ]:
            for i in range(loc.count()):
                t = loc.nth(i).text_content()
                if t and t.strip():
                    msgs.append(t.strip())
        return list(set(msgs))

    def has_validation_error(self) -> bool:
        self.page.wait_for_timeout(600)
        return len(self.get_validation_errors()) > 0

    # ── Helpers ────────────────────────────────────────────────────────────────────

    def _add_row_buttons(self):
        """All visible '+' (add-row) buttons in DOM order."""
        btns = self.page.locator("button:visible").filter(
            has_text=re.compile(r"^\s*\+\s*$")
        )
        if btns.count() == 0:
            btns = self.page.get_by_role("button", name="+")
        return btns

    def _section_plus_button(self, section_text: str, fallback_index: int = 0):
        """Return the '+' button within the section containing section_text.

        Tries increasingly broad locators; falls back to DOM-order index.
        """
        scopes = [
            f"[class*='section']:has-text('{section_text}')",
            f"[class*='card']:has-text('{section_text}')",
            f"[class*='group']:has-text('{section_text}')",
            f"[class*='panel']:has-text('{section_text}')",
            f"[class*='box']:has-text('{section_text}')",
            f"[class*='container']:has-text('{section_text}')",
            f"[class*='wrapper']:has-text('{section_text}')",
        ]
        for scope in scopes:
            btns = self.page.locator(scope).filter(
                has_text=re.compile(re.escape(section_text))
            ).locator("button").filter(has_text=re.compile(r"^\s*\+\s*$"))
            if btns.count() > 0:
                return btns.first
        # Fallback: DOM order (original approach)
        all_btns = self._add_row_buttons()
        if all_btns.count() > fallback_index:
            return all_btns.nth(fallback_index)
        if all_btns.count() > 0:
            return all_btns.first
        return None

    def _find_delete_buttons(self):
        """Return all visible delete/trash action buttons in DOM order."""
        for selector in [
            'button[aria-label*="delete" i]:visible',
            'button[aria-label*="remove" i]:visible',
            '[class*="delete" i] button:visible',
            'button:visible:has(svg[data-testid="DeleteIcon"])',
            'button[class*="ActionIcon"]:visible',
        ]:
            btns = self.page.locator(selector)
            if btns.count() > 0:
                return btns
        return self.page.locator("button:visible:has(svg)")

    def _click_delete_for_input(self, inp_locator) -> bool:
        """Find and click the delete button in the same row as inp_locator.

        Primary strategy: JavaScript DOM traversal to find the nearest button
        in the same row container without relying on unknown class names.
        Fallback: use aria-label-based selectors.
        """
        try:
            result = inp_locator.evaluate(
                """
                (el) => {
                    // Walk up searching for a container with multiple buttons
                    let node = el.parentElement;
                    for (let depth = 0; depth < 8; depth++) {
                        if (!node) break;
                        const btns = Array.from(node.querySelectorAll(':scope button'));
                        // The delete button is typically the last (rightmost) button in the row
                        for (let i = btns.length - 1; i >= 0; i--) {
                            const b = btns[i];
                            if (b.offsetParent !== null) {  // visible
                                b.click();
                                return true;
                            }
                        }
                        node = node.parentElement;
                    }
                    return false;
                }
                """
            )
            self.page.wait_for_timeout(500)
            if result:
                return True
        except Exception as exc:
            log.warning("JS delete traversal failed: %s", exc)

        # Fallback: aria-label or last ActionIcon button
        del_btns = self._find_delete_buttons()
        if del_btns.count() > 0:
            del_btns.last.hover()
            self.page.wait_for_timeout(300)
            del_btns.last.click()
            self.page.wait_for_timeout(500)
            return True
        return False
