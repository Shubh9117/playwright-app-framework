import re
from typing import Optional

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError


class LoginPage:
    """Page Object Model for a login screen.

    Uses sync Playwright API and enterprise-friendly locators.
    """

    def __init__(
        self,
        page: Page,
        success_url_pattern: Optional[str] = r".*/faculty/dashboard.*",
        error_role: Optional[str] = "alert",
    ):
        self.page = page
        self.success_url_pattern = success_url_pattern
        self.error_alert = self.page.get_by_role("alert")
        self.username_input = self.page.locator(
            'input[name=username], input[id*=user i], input[placeholder*="user" i], input[aria-label*="user" i]'
        ).first
        self.password_input = self.page.locator(
            'input[name=password], input[type=password], input[id*=pass i], input[placeholder*="pass" i], input[aria-label*="pass" i]'
        ).first
        self.login_button = self.page.locator(
            'button[type=submit], input[type=submit], button:has-text("Log In"), button:has-text("Login")'
        ).first
        self.forgot_password_link = self.page.locator(
            'a:has-text("Forgot"), a:has-text("forgot"), a:has-text("Reset")'
        )

    def navigate(self, url: str, timeout: int = 15000) -> None:
        """Go to the login page and wait for it to be ready."""
        normalized_url = url.replace("/loginn", "/login")
        try:
            self.page.goto(normalized_url, wait_until="networkidle", timeout=timeout)
            self.page.wait_for_load_state("networkidle", timeout=timeout)
            self.username_input.wait_for(state="visible", timeout=timeout)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(f"Login page did not load within {timeout}ms: {exc}") from exc

    def enter_username(self, username: str, timeout: int = 10000, delay: int = 100) -> None:
        """Type the username field with a visible delay."""
        try:
            self.username_input.wait_for(state="visible", timeout=timeout)
            self.username_input.click()
            self.username_input.fill("")
            self.username_input.type(username, delay=delay)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(f"Username field was not available to enter value: {exc}") from exc

    def enter_password(self, password: str, timeout: int = 10000, delay: int = 100) -> None:
        """Type the password field with a visible delay."""
        try:
            self.password_input.wait_for(state="visible", timeout=timeout)
            self.password_input.click()
            self.password_input.fill("")
            self.password_input.type(password, delay=delay)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(f"Password field was not available to enter value: {exc}") from exc

    def click_login(self, timeout: int = 15000) -> None:
        """Click the login button and wait for navigation or response."""
        try:
            self.login_button.wait_for(state="visible", timeout=timeout)
            with self.page.expect_navigation(url=re.compile(self.success_url_pattern), timeout=timeout):
                self.login_button.click()
            self.page.wait_for_load_state("networkidle", timeout=timeout)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(f"Login action did not complete within {timeout}ms: {exc}") from exc
        except Exception as exc:
            raise RuntimeError(f"Login click did not navigate properly: {exc}") from exc

    def login(
        self,
        username: str,
        password: str,
        url: Optional[str] = None,
        timeout: int = 15000,
    ) -> None:
        """Perform the full login flow."""
        if url:
            self.navigate(url, timeout=timeout)
        self.enter_username(username, timeout=timeout)
        self.enter_password(password, timeout=timeout)
        self.click_login(timeout=timeout)

    def verify_login_success(
        self,
        expected_text: Optional[str] = None,
        timeout: int = 20000,
    ) -> bool:
        """Verify that login succeeded by URL or page content."""
        try:
            self.page.wait_for_url(re.compile(self.success_url_pattern), timeout=timeout)
            self.page.wait_for_load_state("networkidle", timeout=timeout)
            if expected_text:
                self.page.get_by_text(expected_text, exact=False).wait_for(state="visible", timeout=timeout)
            else:
                self.page.get_by_text("Faculty Directory", exact=False).wait_for(state="visible", timeout=timeout)
            return True
        except PlaywrightTimeoutError:
            return False

    def verify_login_failure(
        self,
        expected_error_text: Optional[str] = None,
        timeout: int = 10000,
    ) -> bool:
        """Verify that login failed by checking the error alert."""
        try:
            self.error_alert.wait_for(state="visible", timeout=timeout)
            if expected_error_text:
                self.page.get_by_text(expected_error_text, exact=False).wait_for(state="visible", timeout=timeout)
            return True
        except PlaywrightTimeoutError:
            return False
