"""Event Category page POM.

URL: /apps/Events/{event_id}
Tabs: Event Category | Event Details | Event Involvement | Event Alignment | Event Report

The Event Category tab contains accordion sections (e.g. "Academic Related Event",
"Research Related Event"), each with checkboxes for subcategories.
"""
import re
from typing import List

from playwright.sync_api import Page, TimeoutError as PWTimeout

from configs.settings import TIMEOUT_DEFAULT, TIMEOUT_LONG, TIMEOUT_NETWORK
from utils.logger import get_logger

log = get_logger(__name__)

# Tab names (exact text as they appear in the UI)
TAB_CATEGORY   = "Event Category"
TAB_DETAILS    = "Event Details"
TAB_INVOLVEMENT = "Event Involvement"
TAB_ALIGNMENT  = "Event Alignment"
TAB_REPORT     = "Event Report"


class EventCategoryPage:
    """Automation for the Event Category tab on the event detail/edit page."""

    def __init__(self, page: Page):
        self.page = page

    # ── Tab navigation ────────────────────────────────────────────────────────

    def click_tab(self, tab_name: str) -> None:
        """Click any of the 5 tabs on the event detail page."""
        tab = self.page.get_by_role("tab", name=tab_name, exact=True)
        if tab.count() == 0:
            tab = self.page.get_by_text(tab_name, exact=True)
        tab.first.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        tab.first.click()
        self.page.wait_for_load_state("networkidle", timeout=TIMEOUT_NETWORK)
        log.debug("Clicked tab: %s", tab_name)

    def go_to_category_tab(self) -> None:
        self.click_tab(TAB_CATEGORY)

    def go_to_details_tab(self) -> None:
        self.click_tab(TAB_DETAILS)

    # ── Accordion helpers ─────────────────────────────────────────────────────

    def _accordion_trigger(self, category_name: str):
        """Return the Locator for an accordion header/trigger."""
        return self.page.get_by_text(
            re.compile(re.escape(category_name), re.I), exact=False
        ).first

    def is_accordion_expanded(self, category_name: str) -> bool:
        """Return True if the accordion section is expanded (shows checkboxes)."""
        trigger = self._accordion_trigger(category_name)
        try:
            # Mantine Accordion sets aria-expanded on the control button
            btn = trigger.locator("xpath=ancestor::button").first
            if btn.count() == 0:
                btn = self.page.locator(
                    f'button:has-text("{category_name}")'
                ).first
            return btn.get_attribute("aria-expanded") == "true"
        except Exception:
            # Fallback: check if any visible checkbox is inside the section
            return self._get_section_checkboxes(category_name).count() > 0

    def expand_accordion(self, category_name: str) -> None:
        """Expand an accordion if it is currently collapsed."""
        if not self.is_accordion_expanded(category_name):
            self._accordion_trigger(category_name).click()
            self.page.wait_for_timeout(500)
            log.debug("Expanded accordion: %s", category_name)

    def collapse_accordion(self, category_name: str) -> None:
        """Collapse an accordion if it is currently expanded."""
        if self.is_accordion_expanded(category_name):
            self._accordion_trigger(category_name).click()
            self.page.wait_for_timeout(500)
            log.debug("Collapsed accordion: %s", category_name)

    def expand_all_accordions(self) -> None:
        """Click every collapsed accordion header to expand it."""
        triggers = self.page.locator(
            '[class*="Accordion"][class*="control"], '
            '[class*="accordion"][class*="trigger"], '
            'button[aria-expanded="false"][class*="accordion" i]'
        )
        count = triggers.count()
        for i in range(count):
            t = triggers.nth(i)
            if t.is_visible() and t.get_attribute("aria-expanded") != "true":
                t.click()
                self.page.wait_for_timeout(300)
        log.debug("Expanded all accordions (%d found)", count)

    def get_all_category_names(self) -> List[str]:
        """Return the text of every accordion header on the page."""
        triggers = self.page.locator(
            '[class*="Accordion"][class*="control"], '
            '[class*="accordion-header"], '
            'button[aria-expanded]'
        )
        names = []
        for i in range(triggers.count()):
            t = triggers.nth(i).text_content()
            if t and t.strip():
                names.append(t.strip())
        return names

    # ── Checkbox helpers ──────────────────────────────────────────────────────

    def _get_section_checkboxes(self, category_name: str = ""):
        """Locator for checkboxes inside a named accordion section (or all)."""
        if category_name:
            section = self.page.locator(
                f'[class*="Accordion"][class*="panel"]:near(:text("{category_name}"))'
            )
            if section.count() == 0:
                # Broader fallback – find the accordion item that contains the name
                section = self.page.locator(
                    '[class*="AccordionItem"], [class*="accordion-item"]'
                ).filter(has_text=category_name)
            if section.count() > 0:
                return section.first.locator('input[type="checkbox"]')
        return self.page.locator('input[type="checkbox"]')

    def select_subcategory(self, subcategory_name: str, category_name: str = "") -> None:
        """Check a subcategory checkbox by its label text."""
        cb = self._find_checkbox(subcategory_name, category_name)
        if not cb.is_checked():
            cb.check()
            self.page.wait_for_timeout(200)
            log.debug("Checked: %s", subcategory_name)

    def deselect_subcategory(self, subcategory_name: str, category_name: str = "") -> None:
        """Uncheck a subcategory checkbox."""
        cb = self._find_checkbox(subcategory_name, category_name)
        if cb.is_checked():
            cb.uncheck()
            self.page.wait_for_timeout(200)
            log.debug("Unchecked: %s", subcategory_name)

    def is_subcategory_checked(self, subcategory_name: str) -> bool:
        try:
            return self._find_checkbox(subcategory_name).is_checked()
        except Exception:
            return False

    def _find_checkbox(self, subcategory_name: str, category_name: str = ""):
        """Return the checkbox Locator for a given subcategory label."""
        # Strategy 1: checkbox associated to a label
        cb = self.page.get_by_label(subcategory_name, exact=True)
        if cb.count() == 0:
            cb = self.page.get_by_label(
                re.compile(re.escape(subcategory_name), re.I), exact=False
            )
        if cb.count() > 0:
            return cb.first

        # Strategy 2: label text sibling of a checkbox
        label = self.page.get_by_text(subcategory_name, exact=True).first
        checkbox = label.locator(
            "xpath=preceding-sibling::input[@type='checkbox'] | "
            "xpath=following-sibling::input[@type='checkbox'] | "
            "xpath=../input[@type='checkbox'] | "
            "xpath=../../input[@type='checkbox']"
        )
        if checkbox.count() > 0:
            return checkbox.first

        # Strategy 3: scoped to category section
        if category_name:
            section = self.page.locator(
                '[class*="AccordionItem"], [class*="accordion-item"]'
            ).filter(has_text=category_name).first
            cb = section.get_by_label(subcategory_name, exact=True)
            if cb.count() > 0:
                return cb.first

        raise RuntimeError(f"Checkbox for '{subcategory_name}' not found")

    def get_checked_subcategories(self) -> List[str]:
        """Return labels of all currently checked subcategory checkboxes."""
        checked = []
        boxes = self.page.locator('input[type="checkbox"]:checked')
        for i in range(boxes.count()):
            try:
                label = boxes.nth(i).evaluate(
                    "el => { "
                    "  const lbl = el.labels?.[0]; "
                    "  return lbl ? lbl.innerText.trim() : "
                    "         el.closest('label')?.innerText.trim() || ''; "
                    "}"
                )
                if label:
                    checked.append(label)
            except Exception:
                pass
        return checked

    def select_all_in_category(self, category_name: str) -> int:
        """Select every checkbox in a named accordion section; return count."""
        self.expand_accordion(category_name)
        cbs = self._get_section_checkboxes(category_name)
        count = 0
        for i in range(cbs.count()):
            cb = cbs.nth(i)
            if cb.is_visible() and not cb.is_checked():
                cb.check()
                self.page.wait_for_timeout(100)
                count += 1
        log.debug("Selected %d checkboxes in '%s'", count, category_name)
        return count

    def deselect_all(self) -> None:
        """Uncheck every checked checkbox on the page."""
        boxes = self.page.locator('input[type="checkbox"]:checked')
        for i in range(boxes.count()):
            try:
                boxes.nth(i).uncheck()
                self.page.wait_for_timeout(100)
            except Exception:
                pass

    # ── Save ─────────────────────────────────────────────────────────────────

    def click_save(self) -> None:
        """Click the Save button on the Event Category page."""
        btn = self.page.get_by_role(
            "button", name=re.compile(r"^Save$|^Submit$", re.I)
        )
        if btn.count() == 0:
            btn = self.page.get_by_role(
                "button", name=re.compile(r"Save|Submit", re.I)
            )
        btn.first.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        btn.first.hover()
        self.page.wait_for_timeout(300)
        btn.first.click()
        self.page.wait_for_timeout(1000)
        log.debug("Category Save clicked")

    def verify_save_success(self, timeout: int = 8000) -> bool:
        """Return True if a success notification is visible after save."""
        checks = [
            self.page.get_by_role("alert").filter(
                has_text=re.compile(r"success|saved|updated", re.I)
            ),
            self.page.locator("[class*='mantine-Notification'], [class*='toast' i]").filter(
                has_text=re.compile(r"success|saved|updated", re.I)
            ),
            self.page.get_by_text(re.compile(r"saved.*success|updated.*success", re.I)),
        ]
        for loc in checks:
            try:
                loc.first.wait_for(state="visible", timeout=timeout)
                return True
            except PWTimeout:
                continue
        return False

    def has_unsaved_changes_warning(self) -> bool:
        """Return True if the page shows an unsaved-changes dialog."""
        try:
            return self.page.get_by_text(
                re.compile(r"unsaved|discard|leave", re.I)
            ).count() > 0
        except Exception:
            return False

    # ── Event Details tab (edit) ──────────────────────────────────────────────

    def fill_event_name(self, name: str) -> None:
        """Edit the event name on the Event Details tab (non-modal context)."""
        field = self.page.get_by_label("Event Name", exact=True)
        if field.count() == 0:
            field = self.page.get_by_placeholder("Name of Event")
        field = field.first
        field.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        field.click()
        field.fill("")
        field.type(name, delay=50)

    def fill_start_datetime(self, date_str: str, time_str: str = "09:00 AM") -> None:
        """Fill Start Date & Time on the Event Details edit page (non-modal)."""
        self._fill_datetime_field("Start Date & Time", date_str, time_str)

    def fill_end_datetime(self, date_str: str, time_str: str = "05:00 PM") -> None:
        """Fill End Date & Time on the Event Details edit page (non-modal)."""
        self._fill_datetime_field("End Date & Time", date_str, time_str)

    def _fill_datetime_field(self, label: str, date_str: str, time_str: str) -> None:
        """Click readonly display → fill native date+time inputs → click OK."""
        display = self.page.get_by_label(label, exact=True)
        if display.count() == 0:
            display = self.page.get_by_placeholder(label, exact=True)
        display = display.first
        display.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        display.hover()
        self.page.wait_for_timeout(300)
        display.click()
        self.page.wait_for_timeout(600)

        date_inp = self.page.locator('input[type="date"]:visible').first
        time_inp = self.page.locator('input[type="time"]:visible').first
        date_inp.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)

        from pages.event_form_page import EventFormPage
        date_inp.fill(EventFormPage._iso_date(date_str))
        self.page.wait_for_timeout(200)
        if time_str and time_inp.is_visible(timeout=2000):
            time_inp.fill(EventFormPage._to_24h(time_str))
            self.page.wait_for_timeout(200)

        ok = self.page.get_by_role("button", name="OK", exact=True)
        ok.wait_for(state="visible", timeout=5000)
        ok.hover()
        self.page.wait_for_timeout(200)
        ok.click()
        self.page.wait_for_timeout(500)
        log.debug("DateTime filled (edit): label=%s date=%s time=%s", label, date_str, time_str)

    def select_level(self, value: str) -> None:
        """Select Level of Event in non-modal context."""
        self._select_field("Level of Event", "Select level", value)

    def select_mode(self, value: str) -> None:
        """Select Mode of Conduction in non-modal context."""
        self._select_field("Mode of Conduction", "Select mode", value)

    def select_type(self, value: str) -> None:
        """Select Type of Conduction in non-modal context."""
        self._select_field("Type of Conduction", "Select type", value)

    def _select_field(self, label: str, placeholder: str, value: str) -> None:
        """Select from a Mantine Select dropdown in non-modal (edit page) context."""
        trigger = self.page.get_by_label(label, exact=True)
        if trigger.count() == 0:
            trigger = self.page.get_by_placeholder(placeholder, exact=True)
        trigger = trigger.first
        trigger.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        trigger.hover()
        self.page.wait_for_timeout(300)
        trigger.click()
        self.page.wait_for_timeout(400)

        listbox = self.page.get_by_role("listbox")
        if listbox.count() == 0:
            listbox = self.page.locator(
                '[class*="mantine-Select-dropdown"], [class*="mantine-Combobox-dropdown"]'
            ).first
        listbox.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)

        option = listbox.get_by_role("option", name=re.compile(f"^{re.escape(value)}$", re.I))
        if option.count() == 0:
            option = listbox.get_by_text(value, exact=True)
        if option.count() == 0:
            option = listbox.locator(
                f'[class*="mantine-Select-option"]:has-text("{value}"), '
                f'[class*="mantine-Combobox-option"]:has-text("{value}"), '
                f'li:has-text("{value}")'
            )
        option.first.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        option.first.hover()
        self.page.wait_for_timeout(200)
        option.first.click()
        self.page.wait_for_timeout(300)
        log.debug("Selected '%s' from '%s' (edit page)", value, label)

    def save_event_details(self) -> None:
        """Save the event details form (outside the modal context)."""
        btn = self.page.get_by_role("button", name=re.compile(r"^Save$|^Submit$", re.I))
        if btn.count() == 0:
            btn = self.page.get_by_role("button", name=re.compile(r"Save|Submit|Update", re.I))
        btn.first.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        btn.first.hover()
        self.page.wait_for_timeout(300)
        btn.first.click()
        self.page.wait_for_timeout(1000)

    def verify_details_saved(self, timeout: int = 8000) -> bool:
        return self.verify_save_success(timeout)
