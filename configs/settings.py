"""Central configuration for the automation framework."""
import os
from pathlib import Path

# ── Paths ────────────────────────────────────────────────────────────────────
ROOT_DIR        = Path(__file__).parent.parent
AUTH_DIR        = ROOT_DIR / "auth"
SCREENSHOTS_DIR = ROOT_DIR / "screenshots" / "failures"
REPORTS_DIR     = ROOT_DIR / "reports"
TEST_DATA_DIR   = ROOT_DIR / "test_data"
EXCEL_FILE      = TEST_DATA_DIR / "EventTestCases.xlsx"
AUTH_STATE      = AUTH_DIR / "auth_state.json"

# ── Application ──────────────────────────────────────────────────────────────
BASE_URL    = "https://accreditation.studiumtech.in"
LOGIN_URL   = f"{BASE_URL}/login"
EVENTS_URL  = f"{BASE_URL}/apps/Events"
DASHBOARD_URL_PATTERN = r".*accreditation\.studiumtech\.in/(?!login).*"
EVENTS_URL_PATTERN    = r".*/apps/Events.*"

# ── Credentials (override via environment variables) ─────────────────────────
USERNAME = os.getenv("TEST_USERNAME", "admin@socs.su.in")
PASSWORD = os.getenv("TEST_PASSWORD", "testing#studium")

# ── Browser ──────────────────────────────────────────────────────────────────
HEADLESS     = False
SLOW_MO      = 50
BROWSER_ARGS = [
    "--start-maximized",
    "--disable-infobars",
    "--no-default-browser-check",
]

# ── Timeouts (ms) ────────────────────────────────────────────────────────────
TIMEOUT_SHORT   = 5_000
TIMEOUT_DEFAULT = 15_000
TIMEOUT_LONG    = 30_000
TIMEOUT_NETWORK = 20_000

# ── Network throttle profiles ────────────────────────────────────────────────
NETWORK_SLOW_3G = {
    "offline": False,
    "downloadThroughput": 50_000,
    "uploadThroughput": 20_000,
    "latency": 2_000,
}
NETWORK_FAST_3G = {
    "offline": False,
    "downloadThroughput": 180_000,
    "uploadThroughput": 85_000,
    "latency": 562,
}
NETWORK_OFFLINE = {"offline": True, "downloadThroughput": 0, "uploadThroughput": 0, "latency": 0}
