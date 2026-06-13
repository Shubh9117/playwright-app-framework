"""Event creation / edit form POM.

Handles the Mantine UI modal for Add New Event and the Event Details
tab on the edit page.

Key Mantine behaviours discovered during debugging:
  - Date/time fields are readonly display inputs.  Clicking opens a popover
    with input[type=date] + input[type=time] + OK / Cancel buttons.
  - Pressing Escape closes the parent Modal – use OK button to confirm dates.
  - Dropdowns are input[type=search] (Mantine Select); options render in a
    portal listbox outside the dialog.
"""
import re
from typing import Optional

from playwright.sync_api import Page, TimeoutError as PWTimeout

from configs.settings import TIMEOUT_DEFAULT, TIMEOUT_LONG, TIMEOUT_NETWORK
from utils.logger import get_logger

log = get_logger(__name__)


class EventFormPage:
    """Interactions with the Add New Event modal (and Event Details edit tab)."""

    LEVELS = ["Local", "Regional", "National", "State", "International", "Intra-Institutional"]
    MODES  = ["Online", "Offline", "Hybrid"]
    TYPES  = [
        "Workshop", "Conference", "Sports", "Cultural", "Seminar",
        "Training Program", "Guest Lecture", "Camps", "Days Celebration",
        "Skit/Role Play", "Quiz /Competition / Hackathon Event",
        "Field /Industrial Visit",
    ]

    def __init__(self, page: Page):
        self.page = page

    # ── Modal state ──────────────────────────────────────────────────────────

    def is_modal_open(self) -> bool:
        try:
            return self.page.get_by_role("dialog").is_visible(timeout=2000)
        except Exception:
            return False

    def _modal(self):
        return self.page.get_by_role("dialog")

    def wait_for_modal(self) -> None:
        self._modal().wait_for(state="visible", timeout=TIMEOUT_DEFAULT)

    def close_modal(self) -> None:
        """Close via Cancel button (not Escape – Escape closes the Mantine Modal)."""
        try:
            btn = self._modal().get_by_role(
                "button", name=re.compile(r"^Cancel$", re.I)
            ).first
            if btn.is_visible(timeout=2000):
                btn.click()
                self.page.wait_for_timeout(500)
        except Exception:
            pass

    # ── Event Name ───────────────────────────────────────────────────────────

    def fill_event_name(self, name: str) -> None:
        modal = self._modal()
        field = modal.get_by_label("Event Name", exact=True)
        if field.count() == 0:
            field = modal.get_by_placeholder("Name of Event")
        field = field.first
        field.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        field.click()
        field.fill("")
        field.type(name, delay=50)
        log.debug("Event name filled: %s", name)

    def get_event_name(self) -> str:
        try:
            return self._modal().get_by_label("Event Name", exact=True).first.input_value()
        except Exception:
            return ""

    # ── Date / Time ──────────────────────────────────────────────────────────

    def fill_start_datetime(self, date_str: str, time_str: str = "09:00 AM") -> None:
        self._fill_datetime("Start Date & Time", date_str, time_str)

    def fill_end_datetime(self, date_str: str, time_str: str = "05:00 PM") -> None:
        self._fill_datetime("End Date & Time", date_str, time_str)

    def _fill_datetime(self, label: str, date_str: str, time_str: str) -> None:
        """Click the readonly display input → fill native date/time inputs → click OK."""
        modal = self._modal()
        display = modal.get_by_label(label, exact=True)
        if display.count() == 0:
            display = modal.get_by_placeholder(label, exact=True)
        display = display.first
        display.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        display.hover()
        self.page.wait_for_timeout(300)
        display.click()
        self.page.wait_for_timeout(600)

        date_inp = self.page.locator('input[type="date"]:visible').first
        time_inp = self.page.locator('input[type="time"]:visible').first
        date_inp.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)

        date_inp.fill(self._iso_date(date_str))
        self.page.wait_for_timeout(200)
        if time_str and time_inp.is_visible(timeout=2000):
            time_inp.fill(self._to_24h(time_str))
            self.page.wait_for_timeout(200)

        # Confirm via OK (Escape/Tab has side-effects on Mantine Modal)
        ok = self.page.get_by_role("button", name="OK", exact=True)
        ok.wait_for(state="visible", timeout=5000)
        ok.hover()
        self.page.wait_for_timeout(200)
        ok.click()
        self.page.wait_for_timeout(500)
        log.debug("DateTime filled: label=%s date=%s time=%s", label, date_str, time_str)

    @staticmethod
    def _iso_date(date_str: str) -> str:
        """DD/MM/YYYY → YYYY-MM-DD."""
        if "/" in date_str:
            d, m, y = date_str.split("/")
            return f"{y}-{m}-{d}"
        return date_str

    @staticmethod
    def _to_24h(time_str: str) -> str:
        """'09:00 AM' / '05:00 PM' → '09:00' / '17:00'."""
        t = time_str.strip().upper()
        am_pm = "AM"
        if " AM" in t or " PM" in t:
            parts = t.split()
            t, am_pm = parts[0], parts[1]
        hh, mm = t.split(":")[0], t.split(":")[1]
        hour = int(hh)
        if am_pm == "PM" and hour != 12:
            hour += 12
        elif am_pm == "AM" and hour == 12:
            hour = 0
        return f"{hour:02d}:{mm}"

    # ── Dropdowns (Mantine Select = input[type=search]) ──────────────────────

    def select_level(self, value: str) -> None:
        self._select("Level of Event", "Select level", value)

    def select_mode(self, value: str) -> None:
        self._select("Mode of Conduction", "Select mode", value)

    def select_type(self, value: str) -> None:
        self._select("Type of Conduction", "Select type", value)

    def _select(self, label: str, placeholder: str, value: str) -> None:
        """Click a Mantine Select input and choose an option from the portal listbox."""
        modal = self._modal()
        trigger = modal.get_by_label(label, exact=True)
        if trigger.count() == 0:
            trigger = modal.get_by_placeholder(placeholder, exact=True)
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
        log.debug("Selected '%s' from '%s'", value, label)

    def get_dropdown_options(self, label: str, placeholder: str = "") -> list:
        """Open a dropdown and return all option texts."""
        modal = self._modal()
        trigger = modal.get_by_label(label, exact=True)
        if trigger.count() == 0 and placeholder:
            trigger = modal.get_by_placeholder(placeholder, exact=True)
        trigger.first.click()
        listbox = self.page.get_by_role("listbox")
        listbox.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        opts = [listbox.get_by_role("option").nth(i).text_content()
                for i in range(listbox.get_by_role("option").count())]
        self.page.keyboard.press("Tab")
        return [o.strip() for o in opts if o and o.strip()]

    # ── Save ─────────────────────────────────────────────────────────────────

    def click_save(self) -> None:
        modal = self._modal()
        btn = modal.get_by_role("button", name=re.compile(r"^Save$|^Submit$|^Create$", re.I))
        if btn.count() == 0:
            btn = modal.get_by_role("button", name=re.compile(r"Save|Submit|Create", re.I))
        btn.first.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        btn.first.hover()
        self.page.wait_for_timeout(400)
        btn.first.click()
        self.page.wait_for_timeout(1000)
        log.debug("Save clicked")

    def click_save_multiple(self, count: int = 3, interval_ms: int = 300) -> None:
        """Rapid multi-click to test duplicate-save prevention."""
        modal = self._modal()
        btn = modal.get_by_role("button", name=re.compile(r"Save|Submit", re.I)).first
        btn.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        for _ in range(count):
            if btn.is_visible():
                btn.click()
                self.page.wait_for_timeout(interval_ms)

    def is_save_visible(self) -> bool:
        try:
            return self._modal().get_by_role(
                "button", name=re.compile(r"Save|Submit", re.I)
            ).first.is_visible(timeout=3000)
        except Exception:
            return False

    # ── Post-save verification ────────────────────────────────────────────────

    def wait_for_modal_close(self, timeout: int = None) -> bool:
        timeout = timeout or TIMEOUT_NETWORK
        try:
            self._modal().wait_for(state="hidden", timeout=timeout)
            return True
        except PWTimeout:
            return False

    def verify_success_toast(self, timeout: int = 8000) -> bool:
        """Return True if a success notification appears."""
        checks = [
            self.page.get_by_role("alert").filter(
                has_text=re.compile(r"success|created|saved", re.I)
            ),
            self.page.locator(
                "[class*='mantine-Notification'], [class*='toast' i], [class*='snackbar' i]"
            ).filter(has_text=re.compile(r"success|created|saved|event", re.I)),
            self.page.get_by_text(
                re.compile(r"created.*success|saved.*success|event.*created", re.I)
            ),
        ]
        for loc in checks:
            try:
                loc.first.wait_for(state="visible", timeout=timeout)
                return True
            except PWTimeout:
                continue
        return False

    # ── Validation errors ────────────────────────────────────────────────────

    def get_validation_errors(self) -> list:
        msgs = []
        for loc in [
            self.page.get_by_role("alert"),
            self.page.locator("[class*='mantine-TextInput-error'], [class*='mantine-InputWrapper-error']"),
            self.page.locator("[class*='error' i]").filter(
                has_text=re.compile(r"required|invalid|cannot|must|blank", re.I)
            ),
        ]:
            for i in range(loc.count()):
                t = loc.nth(i).text_content()
                if t and t.strip():
                    msgs.append(t.strip())
        return list(set(msgs))

    def has_validation_error(self) -> bool:
        self.page.wait_for_timeout(800)
        return len(self.get_validation_errors()) > 0

    def has_duplicate_error(self) -> bool:
        self.page.wait_for_timeout(800)
        return self.page.get_by_text(
            re.compile(r"duplicate|already exists|same name", re.I)
        ).count() > 0

    # ── Listing page helpers ──────────────────────────────────────────────────

    def verify_event_in_listing(self, event_name: str) -> bool:
        try:
            search = self.page.get_by_placeholder(re.compile(r"Search", re.I)).first
            if search.is_visible(timeout=3000):
                search.fill(event_name)
                search.press("Enter")
                self.page.wait_for_load_state("networkidle", timeout=TIMEOUT_NETWORK)
            return self.page.get_by_text(event_name, exact=False).count() > 0
        except Exception:
            return False

    def get_academic_year(self) -> Optional[str]:
        try:
            ay = self._modal().get_by_text(
                re.compile(r"AY\s*\d{4}[-]\d{2,4}", re.I)
            )
            return ay.first.text_content() if ay.count() > 0 else None
        except Exception:
            return None

    # ── Calendar popup ────────────────────────────────────────────────────────

    def is_calendar_visible(self) -> bool:
        return self.page.locator('input[type="date"]:visible').count() > 0

    def open_start_calendar(self) -> None:
        modal = self._modal()
        modal.get_by_placeholder("Start Date & Time", exact=True).first.click()
        self.page.wait_for_timeout(600)

    # ── Apply date filter on listing ──────────────────────────────────────────

    def apply_date_filter(self, from_date: str, to_date: str) -> None:
        for label, val in [("From", from_date), ("To", to_date)]:
            f = self.page.get_by_label(re.compile(label, re.I)).first
            if f.is_visible(timeout=3000):
                f.fill(val)
        btn = self.page.get_by_role("button", name=re.compile(r"Apply|Filter", re.I)).first
        if btn.is_visible(timeout=2000):
            btn.click()
            self.page.wait_for_load_state("networkidle", timeout=TIMEOUT_NETWORK)
