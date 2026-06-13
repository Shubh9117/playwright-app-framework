from playwright.sync_api import Page

from tests.pages.dashboard_page import DashboardPage
from tests.pages.login_page import LoginPage


def test_login_page_model_sanity(page: Page) -> None:
    login_page = LoginPage(
        page,
        success_url_pattern=r".*/faculty/dashboard.*",
    )

    login_page.login(
        username="faculty@socs.su.in",
        password="testing#studium",
        url="https://accreditation.studiumtech.in/login",
    )

    dashboard = DashboardPage(page)
    dashboard.wait_for_dashboard(timeout=20000)
    assert page.url.endswith("/faculty/dashboard")
