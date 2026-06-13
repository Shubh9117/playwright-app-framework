import re
from typing import Optional

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError


class DashboardPage:
    """Page Object Model for the logged-in faculty dashboard."""

    def __init__(
        self,
        page: Page,
        dashboard_url_pattern: Optional[str] = r".*/faculty/dashboard.*",
    ):
        self.page = page
        self.dashboard_url_pattern = dashboard_url_pattern
        self.page_title = self.page.get_by_text("Dashboard", exact=False)
        self.faculty_directory_panel = self.page.get_by_text("Faculty Directory", exact=False)
        self.profile_menu = self.page.get_by_role("link", name=re.compile(r"My Profile|Profile", re.I))

    def wait_for_dashboard(self, timeout: int = 20000) -> None:
        """Wait for the dashboard page to load successfully."""
        try:
            self.page.wait_for_url(re.compile(self.dashboard_url_pattern), timeout=timeout)
            self.page_title.wait_for(state="visible", timeout=timeout)
            self.faculty_directory_panel.wait_for(state="visible", timeout=timeout)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                f"Dashboard did not load within {timeout}ms: {exc}"
            ) from exc

    def open_app_grid(self, timeout: int = 15000) -> None:
        """Open the dashboard app grid from the top-right app launcher."""
        app_grid_button = self.page.locator('button:has(svg[data-testid="AppsIcon"])')
        try:
            app_grid_button.wait_for(state="visible", timeout=timeout)
            # Human-like: hover over the grid icon then pause before clicking
            app_grid_button.hover()
            self.page.wait_for_timeout(500)
            app_grid_button.click()
            self.page.get_by_text("Events", exact=False).first.wait_for(state="visible", timeout=timeout)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                f"App grid did not open within {timeout}ms: {exc}"
            ) from exc

    def open_app_by_name(self, app_name: str, timeout: int = 15000) -> None:
        """Open an application tile from the dashboard app grid."""
        app_tile = self.page.get_by_text(app_name, exact=True).first
        try:
            app_tile.wait_for(state="visible", timeout=timeout)
            # Human-like: hover over the app tile then pause before clicking
            app_tile.hover()
            self.page.wait_for_timeout(500)
            app_tile.click()
            self.page.wait_for_load_state("networkidle", timeout=timeout)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                f"Could not open app '{app_name}' within {timeout}ms: {exc}"
            ) from exc

    def navigate_to_module(self, module_name: str, timeout: int = 15000) -> None:
        """Navigate from the dashboard to a named module link."""
        module_link = self.page.get_by_text(module_name, exact=False)
        try:
            module_link.wait_for(state="visible", timeout=timeout)
            module_link.click()
            self.page.wait_for_load_state("networkidle", timeout=timeout)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                f"Could not navigate to module '{module_name}' within {timeout}ms: {exc}"
            ) from exc
