import re
from typing import Optional

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError


class EventsPage:
    """Page Object Model for the Events application within the dashboard."""

    def __init__(
        self,
        page: Page,
        events_url_pattern: Optional[str] = r".*/apps/Events.*",
    ):
        self.page = page
        self.events_url_pattern = events_url_pattern
        self.page_header = self.page.locator(
            'p',
            has_text=re.compile(r'^Events$', re.I),
        ).first
        self.add_event_button = self.page.get_by_role("button", name=re.compile(r"(Add|Create).*Event", re.I))
        self.search_box = self.page.get_by_placeholder(re.compile(r"Search", re.I))

    def wait_for_events_page(self, timeout: int = 20000) -> None:
        """Wait for the Events page to load successfully."""
        try:
            self.page.wait_for_url(re.compile(self.events_url_pattern, re.I), timeout=timeout)
            self.page_header.wait_for(state="visible", timeout=timeout)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                f"Events page did not load within {timeout}ms: {exc}"
            ) from exc

    def click_add_event(self, timeout: int = 15000) -> None:
        """Open the add-event flow if available."""
        try:
            self.add_event_button.wait_for(state="visible", timeout=timeout)
            self.add_event_button.click()
            self.page.wait_for_load_state("networkidle", timeout=timeout)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                f"Add Event button was not clickable within {timeout}ms: {exc}"
            ) from exc

    def search_event(self, query: str, timeout: int = 10000) -> None:
        """Search for an event by name or keyword."""
        try:
            self.search_box.wait_for(state="visible", timeout=timeout)
            self.search_box.fill("")
            self.search_box.type(query, delay=50)
            self.search_box.press("Enter")
            self.page.wait_for_load_state("networkidle", timeout=timeout)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                f"Event search did not complete within {timeout}ms: {exc}"
            ) from exc
