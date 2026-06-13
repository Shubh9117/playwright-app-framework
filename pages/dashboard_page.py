"""Dashboard page POM – app grid and module navigation."""
import re

from playwright.sync_api import Page, TimeoutError as PWTimeout

from configs.settings import BASE_URL, EVENTS_URL, TIMEOUT_DEFAULT, TIMEOUT_LONG, TIMEOUT_NETWORK
from utils.helpers import wait_for_loader_gone
from utils.logger import get_logger

log = get_logger(__name__)


class DashboardPage:
    def __init__(self, page: Page):
        self.page = page

    # ── Grid icon locator ─────────────────────────────────────────────────────

    def _grid_button(self):
        """Locate the 9-dot apps-grid button in the header."""
        strategies = [
            self.page.locator('button:has(svg[data-testid="AppsIcon"])'),
            self.page.locator('[aria-label*="app" i]:not(input)'),
            self.page.locator('[class*="appGrid" i] button, [class*="apps-icon" i]'),
            self.page.locator('button:has(svg):last-of-type'),
        ]
        for loc in strategies:
            try:
                if loc.count() > 0 and loc.first.is_visible(timeout=1000):
                    return loc.first
            except Exception:
                continue
        return self.page.locator('button:has(svg[data-testid="AppsIcon"])').first

    # ── Navigation ────────────────────────────────────────────────────────────

    def go_to_dashboard(self) -> None:
        """Navigate to the base URL and wait for the dashboard."""
        self.page.goto(BASE_URL, wait_until="networkidle", timeout=TIMEOUT_LONG)
        wait_for_loader_gone(self.page)
        log.info("[Dashboard] Navigated to dashboard: %s", self.page.url)

    def wait_for_dashboard(self, timeout: int = 15000) -> bool:
        """Wait until the dashboard has finished loading."""
        try:
            self.page.wait_for_load_state("networkidle", timeout=timeout)
            wait_for_loader_gone(self.page)
            return True
        except PWTimeout:
            return False

    def open_app_grid(self) -> None:
        """Click the 9-dots app-grid icon to open the app drawer."""
        btn = self._grid_button()
        btn.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        btn.hover()
        self.page.wait_for_timeout(400)
        btn.click()
        # Wait for the Events card to become visible in the drawer
        try:
            self.page.get_by_text("Events", exact=False).first.wait_for(
                state="visible", timeout=TIMEOUT_DEFAULT
            )
        except PWTimeout:
            log.warning("[Dashboard] Events app card not immediately visible in grid")
        log.info("[Dashboard] App grid opened")

    def open_app(self, app_name: str) -> None:
        """Click an app tile in the open grid and wait for navigation."""
        # Try exact match first, then partial
        tile = self.page.get_by_text(app_name, exact=True)
        if tile.count() == 0:
            tile = self.page.get_by_text(app_name, exact=False)
        tile.first.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)
        tile.first.hover()
        self.page.wait_for_timeout(400)
        tile.first.click()
        self.page.wait_for_load_state("networkidle", timeout=TIMEOUT_NETWORK)
        wait_for_loader_gone(self.page)
        log.info("[Dashboard] Opened app: %s", app_name)

    def navigate_to_events(self) -> None:
        """Open the grid and click the Events app tile."""
        self.open_app_grid()
        self.open_app("Events")
        log.info("[Dashboard] Events app opened – URL: %s", self.page.url)
