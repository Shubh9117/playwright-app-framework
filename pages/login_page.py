"""Login page POM – human-like typing, eye icon, password visibility."""
import re

from playwright.sync_api import Page, TimeoutError as PWTimeout

from configs.settings import TIMEOUT_DEFAULT, TIMEOUT_LONG
from utils.logger import get_logger

log = get_logger(__name__)


class LoginPage:
    def __init__(self, page: Page):
        self.page = page

    # ── Locators ──────────────────────────────────────────────────────────────

    def _username_field(self):
        """Return the email/username input field."""
        for sel in [
            'input[name=username]',
            'input[name=email]',
            'input[type=email]',
            'input[id*=user i]',
            'input[placeholder*="email" i]',
            'input[placeholder*="user" i]',
        ]:
            loc = self.page.locator(sel)
            try:
                if loc.count() > 0 and loc.first.is_visible(timeout=1000):
                    return loc.first
            except Exception:
                continue
        return self.page.locator('input[name=username]').first

    def _password_field(self):
        """Return the password input field."""
        for sel in [
            'input[type=password]',
            'input[name=password]',
            'input[id*=pass i]',
            'input[placeholder*="pass" i]',
        ]:
            loc = self.page.locator(sel)
            try:
                if loc.count() > 0 and loc.first.is_visible(timeout=1000):
                    return loc.first
            except Exception:
                continue
        return self.page.locator('input[type=password]').first

    def _submit_button(self):
        """Return the login submit button."""
        for sel in [
            'button[type=submit]',
            'button:has-text("LOG IN")',
            'button:has-text("Login")',
            'button:has-text("Log In")',
            'button:has-text("Sign In")',
        ]:
            loc = self.page.locator(sel)
            try:
                if loc.count() > 0 and loc.first.is_visible(timeout=1000):
                    return loc.first
            except Exception:
                continue
        return self.page.locator('button[type=submit]').first

    def _eye_icon_button(self):
        """Return the password-visibility toggle button (eye icon)."""
        candidates = [
            # MUI VisibilityIcon (confirmed present on this app)
            self.page.locator('button:has(svg[data-testid="VisibilityIcon"])'),
            self.page.locator('button:has(svg[data-testid="VisibilityOffIcon"])'),
            # MUI class-based
            self.page.locator('button.MuiIconButton-root:has(svg)'),
            # Aria-label strategies
            self.page.locator('[aria-label*="show password" i]'),
            self.page.locator('[aria-label*="toggle password" i]'),
            self.page.locator('[aria-label*="password" i] button'),
            # Adjacent to password field (works when input and button are siblings)
            self.page.locator('input[type=password] + button'),
            self.page.locator('input[type=password] ~ button'),
            # Class-based fallbacks
            self.page.locator('[class*="eye" i]:not(input)'),
            self.page.locator('[class*="password-toggle" i]'),
            self.page.locator('[class*="visibility" i] button'),
        ]
        for loc in candidates:
            try:
                if loc.count() > 0 and loc.first.is_visible(timeout=500):
                    return loc.first
            except Exception:
                continue
        return None

    # ── Actions ───────────────────────────────────────────────────────────────

    def _type_human(self, locator, text: str, delay_ms: int = 80) -> None:
        """Type text character by character with realistic keystroke delays."""
        locator.click()
        locator.fill("")
        locator.type(text, delay=delay_ms)

    def click_eye_icon(self) -> bool:
        """Click the eye icon to toggle password visibility. Returns True if found."""
        btn = self._eye_icon_button()
        if btn is None:
            log.warning("[Login] Eye icon not found – skipping password reveal step")
            return False
        btn.hover()
        self.page.wait_for_timeout(300)
        btn.click()
        self.page.wait_for_timeout(500)
        log.info("[Login] Eye icon clicked")
        return True

    def is_password_visible(self) -> bool:
        """Return True when the password field is showing plain text (not masked)."""
        # After eye-icon click MUI changes input type from 'password' to 'text'
        return self.page.locator('input[type="password"]:visible').count() == 0

    def login(self, username: str, password: str, url: str) -> None:
        """Full login sequence with human-like typing and password visibility check.

        Steps:
          1. Navigate to login URL
          2. Type email character-by-character (70 ms between keys)
          3. Type password character-by-character (80 ms between keys)
          4. Click Eye icon → validate password is visible
          5. Click submit and wait for redirect
        """
        log.info("[Login] Navigating to %s", url)
        self.page.goto(url, wait_until="networkidle", timeout=TIMEOUT_LONG)

        username_field = self._username_field()
        username_field.wait_for(state="visible", timeout=TIMEOUT_DEFAULT)

        # Step 2 – type username like a human (char by char, 70 ms gaps)
        log.info("[Login] Typing username: %s", username)
        self._type_human(username_field, username, delay_ms=70)
        self.page.wait_for_timeout(400)

        # Step 3 – type password like a human (char by char, 80 ms gaps)
        log.info("[Login] Typing password")
        password_field = self._password_field()
        self._type_human(password_field, password, delay_ms=80)
        self.page.wait_for_timeout(400)

        # Step 4 – click Eye icon and validate password is visible
        revealed = self.click_eye_icon()
        if revealed:
            self.page.wait_for_timeout(400)
            visible = self.is_password_visible()
            if visible:
                log.info("[Login] Password is now visible – proceeding to submit")
            else:
                log.warning("[Login] Password still masked after eye-icon click")
        else:
            log.warning("[Login] Eye icon not found – proceeding without reveal")

        # Step 5 – submit
        self._submit_button().click()
        self.page.wait_for_url(
            re.compile(r".*accreditation\.studiumtech\.in/(?!login).*"),
            timeout=TIMEOUT_LONG,
        )
        self.page.wait_for_load_state("networkidle", timeout=TIMEOUT_LONG)
        log.info("[Login] Login successful – URL: %s", self.page.url)
