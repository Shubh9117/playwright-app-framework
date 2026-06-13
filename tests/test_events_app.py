from playwright.sync_api import Page

from tests.pages.app_flow import AppFlow


def test_events_app_navigation(page: Page) -> None:
    flow = AppFlow(page)
    events_page = flow.login_and_open_events(
        username="faculty@socs.su.in",
        password="faculty#socs",
        login_url="https://accreditation.studiumtech.in/login",
        timeout=30000,
    )

    assert page.url.endswith("/apps/Events") or "/apps/Events" in page.url
    assert events_page.page_header.is_visible()
