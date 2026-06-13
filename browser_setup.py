from typing import Dict, List, Optional

from playwright.sync_api import Browser, BrowserType, Page, sync_playwright


def start_playwright() -> "Playwright":
    return sync_playwright().start()


def launch_browser(
    browser_type: BrowserType,
    headless: bool = False,
    slow_mo: int = 50,
    args: Optional[List[str]] = None,
) -> Browser:
    """Launch a maximized browser with stable settings."""
    return browser_type.launch(
        headless=headless,
        slow_mo=slow_mo,
        args=args or [
            "--start-maximized",
            "--disable-infobars",
            "--no-default-browser-check",
        ],
    )


def new_page(browser: Browser, viewport: Optional[Dict[str, int]] = None) -> Page:
    page = browser.new_page()
    if viewport:
        page.set_viewport_size(viewport)
    return page
