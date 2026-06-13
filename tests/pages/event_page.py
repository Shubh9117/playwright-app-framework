"""Page Object Model for Event Creation and Management.

Covers all 31 test cases EVT_CRE_001 - EVT_CRE_031.

App uses Mantine UI:
  - Datetime fields: readonly text display input; clicking opens a Mantine Popover
    that contains an input[type=date] and input[type=time].
  - Dropdown fields: input[type=search] (Mantine Select); clicking opens a listbox portal
    with [role=option] items.
  - IMPORTANT: Escape closes the parent Mantine Modal.  Always use Tab to exit pickers.
"""
import re
from typing import Optional

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError


class EventPage:
    """POM for Events -> Manage Event -> Add New Event flow."""

    # Exact dropdown values as they appear in the UI
    LEVELS = [
        "Local", "National", "International",
        "State", "Regional", "Intra- International",
    ]
    MODES = ["Online", "Offline", "Hybrid"]
    TYPES = [
        "Workshop", "Conference", "Sports", "Cultural", "Seminar",
        "Training Program", "Guest Lecture", "Camps", "Days Celebration",
        "Skit/Role Play", "Quiz /Competition / Hackathon Event",
        "Field /Industrial Visit",
    ]

    def __init__(self, page: Page, events_url_pattern: str = r".*/apps/Events.*"):
        self.page = page
        self.events_url_pattern = events_url_pattern
        self.timeout = 15000
        self.network_timeout = 20000

    # ==================== Navigation ====================

    def navigate_to_manage_event(self, timeout: int = None) -> None:
        """Click 'Manage Event' in the Events app sidebar."""
        timeout = timeout or self.network_timeout
        try:
            add_btn = self.page.get_by_role(
                "button", name=re.compile(r"Add.*New.*Event|Add.*Event", re.I)
            )
            if add_btn.is_visible(timeout=3000):
                return
        except Exception:
            pass

        try:
            manage_link = self.page.get_by_text(
                re.compile(r"Manage\s*Event", re.I), exact=False
            )
            if manage_link.count() == 0:
                manage_link = self.page.get_by_role(
                    "menuitem", name=re.compile(r"Manage\s*Event", re.I)
                )
            manage_link.first.wait_for(state="visible", timeout=timeout)
            manage_link.first.hover()
            self.page.wait_for_timeout(400)
            manage_link.first.click()
            self.page.wait_for_load_state("networkidle", timeout=timeout)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                f"Could not navigate to Manage Event within {timeout}ms: {exc}"
            ) from exc

    def click_add_new_event(self, timeout: int = None) -> None:
        """Click the 'Add New Event' button and wait for the modal to open."""
        timeout = timeout or self.timeout
        try:
            add_btn = self.page.get_by_role(
                "button", name=re.compile(r"Add.*New.*Event|Add.*Event|New.*Event", re.I)
            )
            if add_btn.count() == 0:
                add_btn = self.page.get_by_text(
                    re.compile(r"Add\s*New\s*Event", re.I), exact=False
                )
            add_btn.first.wait_for(state="visible", timeout=timeout)
            add_btn.first.hover()
            self.page.wait_for_timeout(400)
            add_btn.first.click()
            self._wait_for_modal(timeout=timeout)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                f"Add New Event button not clickable within {timeout}ms: {exc}"
            ) from exc

    def _wait_for_modal(self, timeout: int = None) -> None:
        """Wait for the event creation dialog/modal to become visible."""
        timeout = timeout or self.timeout
        try:
            self.page.get_by_role("dialog").wait_for(state="visible", timeout=timeout)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                f"Event creation modal did not open within {timeout}ms: {exc}"
            ) from exc

    def is_modal_open(self) -> bool:
        """Return True if the event creation modal is currently visible."""
        try:
            return self.page.get_by_role("dialog").is_visible(timeout=2000)
        except Exception:
            return False

    def close_modal_if_open(self) -> None:
        """Close the modal by clicking a close/cancel button (not Escape)."""
        if not self.is_modal_open():
            return
        try:
            modal = self.page.get_by_role("dialog")
            close_btn = modal.get_by_role(
                "button", name=re.compile(r"Close|Cancel|X", re.I)
            )
            if close_btn.count() > 0 and close_btn.first.is_visible():
                close_btn.first.click()
                self.page.wait_for_timeout(600)
                return
            # Fallback: click the backdrop (outside the modal box)
            self.page.locator("[class*='Overlay'], [class*='overlay']").first.click()
            self.page.wait_for_timeout(600)
        except Exception:
            pass

    # ==================== Form Interactions ====================

    def fill_event_name(self, name: str, timeout: int = None) -> None:
        """Fill the Event Name text field inside the creation modal."""
        timeout = timeout or self.timeout
        try:
            modal = self.page.get_by_role("dialog")
            # Label is "Event Name", placeholder is "Name of Event"
            field = modal.get_by_label("Event Name", exact=False)
            if field.count() == 0:
                field = modal.get_by_placeholder("Name of Event")
            if field.count() == 0:
                field = modal.get_by_label(
                    re.compile(r"Event\s*Name|Name.*Event|Title", re.I), exact=False
                )
            field = field.first
            field.wait_for(state="visible", timeout=timeout)
            field.click()
            field.fill("")
            field.type(name, delay=50)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                f"Event Name field not found within {timeout}ms: {exc}"
            ) from exc

    def get_event_name_value(self) -> str:
        """Return the current value of the Event Name input field."""
        try:
            modal = self.page.get_by_role("dialog")
            return modal.get_by_label("Event Name", exact=False).first.input_value()
        except Exception:
            return ""

    def fill_start_datetime(
        self, date_str: str, time_str: str = "09:00 AM", timeout: int = None
    ) -> None:
        """Fill the Start Date & Time field via the Mantine DateTimePicker popup."""
        self._fill_datetime_field(
            display_label="Start Date & Time",
            display_placeholder="Start Date & Time",
            date_str=date_str,
            time_str=time_str,
            timeout=timeout,
        )

    def fill_end_datetime(
        self, date_str: str, time_str: str = "05:00 PM", timeout: int = None
    ) -> None:
        """Fill the End Date & Time field via the Mantine DateTimePicker popup."""
        self._fill_datetime_field(
            display_label="End Date & Time",
            display_placeholder="End Date & Time",
            date_str=date_str,
            time_str=time_str,
            timeout=timeout,
        )

    @staticmethod
    def _to_iso_date(date_str: str) -> str:
        """Convert DD/MM/YYYY -> YYYY-MM-DD for input[type=date]."""
        if "/" in date_str:
            parts = date_str.split("/")
            if len(parts) == 3:
                return f"{parts[2]}-{parts[1]}-{parts[0]}"
        return date_str  # already ISO or unknown format

    @staticmethod
    def _to_24h_time(time_str: str) -> str:
        """Convert '09:00 AM' / '05:00 PM' -> '09:00' / '17:00' for input[type=time]."""
        t = time_str.strip().upper()
        am_pm = ""
        if " AM" in t or " PM" in t:
            parts = t.split(" ")
            t = parts[0]
            am_pm = parts[1] if len(parts) > 1 else ""
        hh, mm = t.split(":")[0], t.split(":")[1] if ":" in t else ("00", "00")
        hour = int(hh)
        if am_pm == "PM" and hour != 12:
            hour += 12
        elif am_pm == "AM" and hour == 12:
            hour = 0
        return f"{hour:02d}:{mm}"

    def _fill_datetime_field(
        self,
        display_label: str,
        display_placeholder: str,
        date_str: str,
        time_str: str = None,
        timeout: int = None,
    ) -> None:
        """Fill a Mantine DateTimePicker field.

        Interaction:
          1. Click the readonly display input to open the Mantine DateTimePicker popover.
          2. Fill input[type=date] (ISO format YYYY-MM-DD) and input[type=time] (HH:MM 24h).
          3. Click the OK button in the popover to confirm the selection.
             (NOT Escape - Escape closes the parent Modal; NOT Tab - Tab auto-opens the next picker.)
        """
        timeout = timeout or self.timeout
        try:
            modal = self.page.get_by_role("dialog")

            # Locate the readonly display input by label or placeholder
            display_input = modal.get_by_label(display_label, exact=True)
            if display_input.count() == 0:
                display_input = modal.get_by_placeholder(display_placeholder, exact=True)
            if display_input.count() == 0:
                display_input = modal.get_by_label(
                    re.compile(re.escape(display_label), re.I), exact=False
                )

            display_input = display_input.first
            display_input.wait_for(state="visible", timeout=timeout)

            # Human-like: hover then click to open the DateTimePicker popover
            display_input.hover()
            self.page.wait_for_timeout(300)
            display_input.click()
            self.page.wait_for_timeout(600)

            # The popover renders input[type=date] and input[type=time] on the page
            date_input = self.page.locator('input[type="date"]:visible').first
            time_input = self.page.locator('input[type="time"]:visible').first

            date_input.wait_for(state="visible", timeout=timeout)

            # Fill date in ISO format (YYYY-MM-DD) - required by input[type=date]
            iso_date = self._to_iso_date(date_str)
            date_input.fill(iso_date)
            self.page.wait_for_timeout(300)

            # Fill time in 24h format (HH:MM) - required by input[type=time]
            if time_str:
                time_24 = self._to_24h_time(time_str)
                if time_input.is_visible(timeout=2000):
                    time_input.fill(time_24)
                    self.page.wait_for_timeout(300)

            # Click OK to confirm - the Mantine DateTimePicker popover has OK/Cancel buttons.
            # OK closes the popover cleanly without side effects.
            ok_btn = self.page.get_by_role("button", name="OK", exact=True)
            ok_btn.wait_for(state="visible", timeout=5000)
            ok_btn.hover()
            self.page.wait_for_timeout(200)
            ok_btn.click()
            self.page.wait_for_timeout(600)

        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                f"DateTime field '{display_label}' not found within {timeout}ms: {exc}"
            ) from exc
        except Exception as exc:
            raise RuntimeError(f"Failed to fill datetime '{display_label}': {exc}") from exc

    # ==================== Dropdown Interactions ====================

    def select_level(self, level: str, timeout: int = None) -> None:
        """Select Level of Event from the Mantine Select dropdown."""
        self._select_mantine_dropdown(
            label="Level of Event",
            placeholder="Select level",
            value=level,
            timeout=timeout,
        )

    def select_mode(self, mode: str, timeout: int = None) -> None:
        """Select Mode of Conduction from the Mantine Select dropdown."""
        self._select_mantine_dropdown(
            label="Mode of Conduction",
            placeholder="Select mode",
            value=mode,
            timeout=timeout,
        )

    def select_type(self, event_type: str, timeout: int = None) -> None:
        """Select Type of Conduction from the Mantine Select dropdown."""
        self._select_mantine_dropdown(
            label="Type of Conduction",
            placeholder="Select type",
            value=event_type,
            timeout=timeout,
        )

    def _select_mantine_dropdown(
        self,
        label: str,
        placeholder: str,
        value: str,
        timeout: int = None,
    ) -> None:
        """Open a Mantine Select dropdown and click the matching option.

        Mantine Select renders as input[type=search]. Clicking it opens a portal
        listbox with [role=option] items.
        """
        timeout = timeout or self.timeout
        try:
            modal = self.page.get_by_role("dialog")

            # Find the search input by label or placeholder
            trigger = modal.get_by_label(label, exact=True)
            if trigger.count() == 0:
                trigger = modal.get_by_placeholder(placeholder, exact=True)
            if trigger.count() == 0:
                trigger = modal.get_by_label(
                    re.compile(re.escape(label), re.I), exact=False
                )

            trigger = trigger.first
            trigger.wait_for(state="visible", timeout=timeout)

            # Human-like: hover over trigger before clicking
            trigger.hover()
            self.page.wait_for_timeout(350)
            trigger.click()
            self.page.wait_for_timeout(400)

            # Mantine Select renders options in a portal (listbox)
            # Search on the full page (not scoped to modal)
            listbox = self.page.get_by_role("listbox")
            if listbox.count() == 0:
                # Fallback: Mantine portal with data attribute or class
                listbox = self.page.locator(
                    '[class*="mantine-Select-dropdown"], [class*="mantine-Combobox-dropdown"]'
                ).first

            listbox.wait_for(state="visible", timeout=timeout)

            # Find the option
            option = listbox.get_by_role("option", name=re.compile(f"^{re.escape(value)}$", re.I))
            if option.count() == 0:
                option = listbox.get_by_text(value, exact=True)
            if option.count() == 0:
                option = listbox.locator(
                    f'[class*="mantine-Select-option"]:has-text("{value}"), '
                    f'[class*="mantine-Combobox-option"]:has-text("{value}"), '
                    f'li:has-text("{value}")'
                )

            option.first.wait_for(state="visible", timeout=timeout)
            # Human-like: hover over option before clicking
            option.first.hover()
            self.page.wait_for_timeout(250)
            option.first.click()
            self.page.wait_for_timeout(400)

        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                f"Dropdown '{label}' -> '{value}' not accessible within {timeout}ms: {exc}"
            ) from exc
        except Exception as exc:
            raise RuntimeError(
                f"Failed to select '{value}' from dropdown '{label}': {exc}"
            ) from exc

    def get_dropdown_options(self, label: str, placeholder: str = "", timeout: int = None) -> list:
        """Open a Mantine Select dropdown and return all visible option labels."""
        timeout = timeout or self.timeout
        try:
            modal = self.page.get_by_role("dialog")
            trigger = modal.get_by_label(label, exact=True)
            if trigger.count() == 0 and placeholder:
                trigger = modal.get_by_placeholder(placeholder, exact=True)
            trigger.first.click()

            listbox = self.page.get_by_role("listbox")
            listbox.wait_for(state="visible", timeout=timeout)

            options = []
            opts = listbox.get_by_role("option")
            for i in range(opts.count()):
                text = opts.nth(i).text_content()
                if text and text.strip():
                    options.append(text.strip())

            self.page.keyboard.press("Tab")
            return options
        except Exception as exc:
            raise RuntimeError(f"Failed to get options for '{label}': {exc}") from exc

    def get_level_options(self, timeout: int = None) -> list:
        return self.get_dropdown_options("Level of Event", "Select level", timeout)

    def get_mode_options(self, timeout: int = None) -> list:
        return self.get_dropdown_options("Mode of Conduction", "Select mode", timeout)

    def get_type_options(self, timeout: int = None) -> list:
        return self.get_dropdown_options("Type of Conduction", "Select type", timeout)

    # ==================== Save / Submit ====================

    def click_save(self, timeout: int = None) -> None:
        """Click the Save / Submit button inside the event creation modal."""
        timeout = timeout or self.timeout
        try:
            modal = self.page.get_by_role("dialog")
            save_btn = modal.get_by_role(
                "button", name=re.compile(r"^Save$|^Submit$|^Create$", re.I)
            )
            if save_btn.count() == 0:
                save_btn = modal.get_by_role(
                    "button", name=re.compile(r"Save|Submit|Create", re.I)
                )
            save_btn.first.wait_for(state="visible", timeout=timeout)
            save_btn.first.hover()
            self.page.wait_for_timeout(400)
            save_btn.first.click()
            self.page.wait_for_timeout(1000)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                f"Save button not clickable within {timeout}ms: {exc}"
            ) from exc

    def click_save_multiple_times(self, count: int = 3, interval_ms: int = 300) -> None:
        """Rapidly click Save multiple times to verify duplicate-prevention."""
        try:
            modal = self.page.get_by_role("dialog")
            save_btn = modal.get_by_role(
                "button", name=re.compile(r"Save|Submit|Create", re.I)
            ).first
            save_btn.wait_for(state="visible", timeout=self.timeout)
            for _ in range(count):
                if save_btn.is_visible():
                    save_btn.click()
                    self.page.wait_for_timeout(interval_ms)
        except Exception as exc:
            raise RuntimeError(f"Failed to click Save multiple times: {exc}") from exc

    def is_save_button_visible(self) -> bool:
        try:
            modal = self.page.get_by_role("dialog")
            return modal.get_by_role(
                "button", name=re.compile(r"Save|Submit", re.I)
            ).first.is_visible(timeout=3000)
        except Exception:
            return False

    def is_save_button_enabled(self) -> bool:
        try:
            modal = self.page.get_by_role("dialog")
            return modal.get_by_role(
                "button", name=re.compile(r"Save|Submit", re.I)
            ).first.is_enabled(timeout=3000)
        except Exception:
            return False

    # ==================== Calendar Popup ====================

    def open_start_date_calendar(self, timeout: int = None) -> None:
        """Click the Start Date & Time display input to open the picker popup."""
        try:
            modal = self.page.get_by_role("dialog")
            display = modal.get_by_placeholder("Start Date & Time", exact=True).first
            display.click()
            self.page.wait_for_timeout(600)
        except Exception as exc:
            raise RuntimeError(f"Failed to open calendar popup: {exc}") from exc

    def is_calendar_popup_visible(self) -> bool:
        """Return True if a date-picker popup is currently open."""
        try:
            return self.page.locator('input[type="date"]:visible').count() > 0
        except Exception:
            return False

    # ==================== Post-Save Verification ====================

    def verify_success_toast(self, timeout: int = None) -> bool:
        """Return True if a success toast / snackbar appears after saving."""
        timeout = timeout or 8000
        indicators = [
            self.page.get_by_role("alert").filter(
                has_text=re.compile(r"success|created|saved", re.I)
            ),
            self.page.locator(
                "[class*='toast' i], [class*='snackbar' i], [class*='notification' i], "
                "[class*='mantine-Notification']"
            ).filter(has_text=re.compile(r"success|created|saved|event", re.I)),
            self.page.get_by_text(
                re.compile(r"Event.*created|saved.*successfully|created.*successfully", re.I)
            ),
        ]
        for indicator in indicators:
            try:
                indicator.first.wait_for(state="visible", timeout=timeout)
                return True
            except PlaywrightTimeoutError:
                continue
        return False

    def get_success_message(self) -> Optional[str]:
        try:
            alert = self.page.get_by_role("alert").first
            if alert.is_visible(timeout=2000):
                return alert.text_content()
            toast = self.page.locator(
                "[class*='toast' i], [class*='snackbar' i], [class*='mantine-Notification']"
            ).first
            if toast.is_visible(timeout=2000):
                return toast.text_content()
        except Exception:
            pass
        return None

    def wait_for_modal_close(self, timeout: int = None) -> bool:
        """Wait for the modal to close after saving; return True if it closed."""
        timeout = timeout or self.network_timeout
        try:
            self.page.get_by_role("dialog").wait_for(state="hidden", timeout=timeout)
            return True
        except PlaywrightTimeoutError:
            return False

    def verify_event_in_listing(self, event_name: str, timeout: int = None) -> bool:
        """Search for event_name in the listing and return True if found."""
        timeout = timeout or self.timeout
        try:
            search_box = self.page.get_by_placeholder(
                re.compile(r"Search", re.I)
            ).first
            if search_box.is_visible(timeout=3000):
                search_box.fill("")
                search_box.type(event_name, delay=50)
                search_box.press("Enter")
                self.page.wait_for_load_state(
                    "networkidle", timeout=self.network_timeout
                )
            return self.page.get_by_text(event_name, exact=False).count() > 0
        except Exception:
            return False

    # ==================== Validation Errors ====================

    def get_validation_errors(self) -> list:
        """Collect all visible form validation / error messages."""
        try:
            msgs = []
            locators = [
                self.page.get_by_role("alert"),
                self.page.locator(
                    "p.mantine-TextInput-error, "
                    "[class*='mantine-TextInput-error'], "
                    "[class*='mantine-Select-error'], "
                    "[class*='mantine-InputWrapper-error']"
                ),
                self.page.locator("[class*='error' i]").filter(
                    has_text=re.compile(
                        r"required|invalid|error|cannot|must|blank|field", re.I
                    )
                ),
            ]
            for loc in locators:
                for i in range(loc.count()):
                    text = loc.nth(i).text_content()
                    if text and text.strip():
                        msgs.append(text.strip())
            return list(set(msgs))
        except Exception:
            return []

    def verify_validation_error_shown(self, timeout: int = 5000) -> bool:
        """Return True if at least one validation error is visible."""
        self.page.wait_for_timeout(1000)
        return len(self.get_validation_errors()) > 0

    def verify_duplicate_error_shown(self, timeout: int = 5000) -> bool:
        """Return True if a duplicate-event error message is shown."""
        self.page.wait_for_timeout(1000)
        try:
            duplicate_msg = self.page.get_by_text(
                re.compile(r"duplicate|already exists|same name", re.I)
            )
            return duplicate_msg.count() > 0
        except Exception:
            return False

    # ==================== Academic Year Display ====================

    def get_academic_year_display(self) -> Optional[str]:
        """Return the auto-calculated Academic Year text shown inside the modal."""
        try:
            modal = self.page.get_by_role("dialog")
            ay = modal.get_by_text(
                re.compile(r"AY\s*\d{4}[-]\d{2,4}|Academic\s*Year", re.I)
            )
            if ay.count() > 0:
                return ay.first.text_content()
            return None
        except Exception:
            return None

    # ==================== Date Filter (Listing Page) ====================

    def apply_date_filter(
        self, from_date: str, to_date: str, timeout: int = None
    ) -> None:
        """Apply a date-range filter on the Manage Events listing page."""
        timeout = timeout or self.timeout
        try:
            from_field = self.page.get_by_label(
                re.compile(r"From|Start.*Filter|Filter.*From", re.I)
            ).first
            to_field = self.page.get_by_label(
                re.compile(r"To|End.*Filter|Filter.*To", re.I)
            ).first

            if from_field.is_visible(timeout=3000):
                from_field.fill(from_date)
            if to_field.is_visible(timeout=3000):
                to_field.fill(to_date)

            apply_btn = self.page.get_by_role(
                "button", name=re.compile(r"Apply|Filter|Search", re.I)
            ).first
            if apply_btn.is_visible(timeout=2000):
                apply_btn.click()
                self.page.wait_for_load_state("networkidle", timeout=timeout)
        except Exception as exc:
            raise RuntimeError(f"Failed to apply date filter: {exc}") from exc

    # ==================== Utilities ====================

    def take_screenshot(self, path: str) -> None:
        try:
            self.page.screenshot(path=path)
        except Exception as exc:
            raise RuntimeError(f"Screenshot failed: {exc}") from exc

    def wait_for_network_idle(self, timeout: int = None) -> None:
        try:
            self.page.wait_for_load_state(
                "networkidle", timeout=timeout or self.network_timeout
            )
        except PlaywrightTimeoutError:
            pass
