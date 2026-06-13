from typing import Optional

from playwright.sync_api import Page

from tests.pages.dashboard_page import DashboardPage
from tests.pages.events_page import EventsPage
from tests.pages.login_page import LoginPage


class AppFlow:
    """Reusable flow helper for login and Events app navigation."""

    def __init__(self, page: Page):
        self.page = page
        self.login_page = LoginPage(page)
        self.dashboard = DashboardPage(page)
        self.events_page = EventsPage(page)

    def login_and_open_events(
        self,
        username: str,
        password: str,
        login_url: str,
        timeout: int = 30000,
    ) -> EventsPage:
        self.login_page.login(
            username=username,
            password=password,
            url=login_url,
            timeout=timeout,
        )
        self.dashboard.wait_for_dashboard(timeout=timeout)
        self.dashboard.open_app_grid(timeout=timeout)
        self.dashboard.open_app_by_name("Events", timeout=timeout)
        self.events_page.wait_for_events_page(timeout=timeout)
        self.page.wait_for_timeout(5000)
        return self.events_page
