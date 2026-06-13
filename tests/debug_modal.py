"""Debug: test TC_005 flow to find what's happening after fill_start_datetime."""
import re
import os

from playwright.sync_api import sync_playwright

TEST_USERNAME = os.getenv("TEST_USERNAME", "faculty@socs.su.in")
TEST_PASSWORD = os.getenv("TEST_PASSWORD", "faculty#socs")
LOGIN_URL = "https://accreditation.studiumtech.in/login"


def navigate_to_modal(page):
    page.goto(LOGIN_URL, wait_until="networkidle")
    page.locator('input[name=username], input[type=text]').first.fill(TEST_USERNAME)
    page.locator('input[type=password]').first.fill(TEST_PASSWORD)
    page.locator('button[type=submit], button:has-text("Login")').first.click()
    page.wait_for_url(re.compile(r".*/dashboard.*"), timeout=30000)
    page.wait_for_timeout(2000)

    btn = page.locator('button:has(svg[data-testid="AppsIcon"])')
    btn.wait_for(state="visible", timeout=15000)
    btn.hover(); page.wait_for_timeout(500); btn.click()
    page.get_by_text("Events", exact=True).first.wait_for(state="visible", timeout=10000)
    page.get_by_text("Events", exact=True).first.hover(); page.wait_for_timeout(400)
    page.get_by_text("Events", exact=True).first.click()
    page.wait_for_load_state("networkidle", timeout=15000)
    page.wait_for_timeout(3000)

    ml = page.get_by_text(re.compile(r"Manage\s*Event", re.I), exact=False).first
    ml.wait_for(state="visible", timeout=15000)
    ml.hover(); page.wait_for_timeout(400); ml.click()
    page.wait_for_load_state("networkidle", timeout=15000)
    page.wait_for_timeout(2000)

    ab = page.get_by_role("button", name=re.compile(r"Add.*New.*Event|Add.*Event", re.I)).first
    ab.wait_for(state="visible", timeout=15000)
    ab.hover(); page.wait_for_timeout(400); ab.click()
    page.get_by_role("dialog").wait_for(state="visible", timeout=15000)
    page.wait_for_timeout(1500)


def check_state(page, label):
    dlg = page.get_by_role("dialog")
    modal_open = dlg.count() > 0 and dlg.is_visible()
    date_inputs = page.locator('input[type="date"]:visible').count()
    time_inputs = page.locator('input[type="time"]:visible').count()
    end_date_by_label = page.get_by_label("End Date & Time", exact=True).count()
    end_date_by_ph = page.get_by_placeholder("End Date & Time", exact=True).count()
    print(f"\n--- {label} ---")
    print(f"  Modal open:      {modal_open}")
    print(f"  type=date count: {date_inputs}")
    print(f"  type=time count: {time_inputs}")
    print(f"  End by label:    {end_date_by_label}")
    print(f"  End by ph:       {end_date_by_ph}")


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=50, args=["--window-size=1180,664", "--force-device-scale-factor=1"])
        ctx = browser.new_context(viewport={"width": 1180, "height": 664}, screen={"width": 1180, "height": 664})
        page = ctx.new_page()

        print("\n=== TEST: TC_005 flow (no event name fill first) ===")
        navigate_to_modal(page)
        check_state(page, "After modal open")
        page.screenshot(path="tests/screenshots/step1_modal_open.png")

        # Click start date display input
        modal = page.get_by_role("dialog")
        start_display = modal.get_by_placeholder("Start Date & Time", exact=True).first
        start_display.hover(); page.wait_for_timeout(300); start_display.click()
        page.wait_for_timeout(600)
        check_state(page, "After clicking Start Date display input")
        page.screenshot(path="tests/screenshots/step2_start_date_popover.png")

        # Fill date and time
        date_input = page.locator('input[type="date"]:visible').first
        time_input = page.locator('input[type="time"]:visible').first
        date_input.fill("2025-07-15"); page.wait_for_timeout(300)
        time_input.fill("09:00"); page.wait_for_timeout(300)
        check_state(page, "After filling start date/time")
        page.screenshot(path="tests/screenshots/step3_after_fill_start.png")

        # Press Tab
        page.keyboard.press("Tab"); page.wait_for_timeout(500)
        check_state(page, "After Tab key")
        page.screenshot(path="tests/screenshots/step4_after_tab.png")

        # Does the Mantine DateTimePicker have a "save/confirm" button we need to click?
        print("\n=== Looking for confirm/ok buttons in popover ===")
        btns = page.locator("button:visible")
        for i in range(btns.count()):
            txt = btns.nth(i).text_content() or ""
            cls = (btns.nth(i).get_attribute("class") or "")[:60]
            print(f"  btn[{i}]: text={txt!r} cls={cls[:60]}")

        # Try clicking somewhere neutral (the modal header area)
        # Find the modal header/title text
        modal_text = modal.locator("h1, h2, h3, [class*='title'], [class*='Title']")
        print(f"\nModal title elements: {modal_text.count()}")
        for i in range(min(modal_text.count(), 5)):
            print(f"  [{i}]: {modal_text.nth(i).text_content()!r}")

        # Try clicking on any text in the modal that is NOT an input
        print("\nAll text-only elements in modal (not inputs):")
        paras = modal.locator("p, span, div[class*='label'], label")
        for i in range(min(paras.count(), 5)):
            txt = paras.nth(i).text_content() or ""
            if txt.strip() and "Date" not in txt and "Event" not in txt:
                print(f"  [{i}]: text={txt[:40]!r}")
                break

        print("\nScreenshots saved. Check tests/screenshots/")
        browser.close()


if __name__ == "__main__":
    run()
