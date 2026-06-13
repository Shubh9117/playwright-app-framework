# AI QA Automation Framework - Events Application

A comprehensive Playwright-based test automation framework for the Events application with Page Object Model, Excel-based test data management, and production-ready error handling.

## 🎯 Features

- **Playwright Sync API** - Reliable browser automation
- **Page Object Model (POM)** - Reusable, maintainable test code
- **Excel Test Data** - Easy test case management with openpyxl
- **Automated Result Tracking** - PASS/FAIL status with timestamps
- **Screenshot Capture** - Automatic screenshots on test failures
- **Comprehensive Error Handling** - Clear error messages and validation
- **Modular Design** - Reusable fixtures and helper methods
- **Production-Ready** - Clean, documented, scalable code

## 📦 Project Structure

```
ai-qa-automation/
├── browser_setup.py                 # Browser configuration
├── tests/
│   ├── conftest.py                  # Pytest fixtures
│   ├── test_login.py                # Login automation
│   ├── test_event_creation.py       # Event creation automation ⭐ NEW
│   ├── create_test_excel.py         # Excel generator ⭐ NEW
│   ├── pages/
│   │   ├── login_page.py            # Login POM
│   │   ├── dashboard_page.py        # Dashboard POM
│   │   ├── events_page.py           # Events listing POM
│   │   ├── app_flow.py              # Reusable flows
│   │   └── event_page.py            # Event creation POM ⭐ NEW
│   ├── support/
│   │   └── excel_handler.py         # Excel utility ⭐ NEW
│   └── screenshots/                 # Failure screenshots
├── test_data/
│   └── EventTestCases.xlsx          # Test cases ⭐ AUTO-GENERATED
├── EVENT_CREATION_GUIDE.md          # Event creation documentation ⭐ NEW
├── venv/                            # Python virtual environment
└── README.md                         # This file
```

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.8+
- Git
- PowerShell (for Windows)

### 2. Setup Virtual Environment

```bash
cd ai-qa-automation
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install playwright pytest openpyxl
playwright install chromium
```

### 4. Generate Test Data

```bash
python tests/create_test_excel.py
```

This creates `test_data/EventTestCases.xlsx` with sample test cases.

### 5. Update Configuration

Edit test credentials in `tests/test_event_creation.py`:

```python
TEST_USERNAME = "your_username"
TEST_PASSWORD = "your_password"
LOGIN_URL = "https://your-app-url/login"
```

### 6. Run Tests

```bash
# Main event creation tests
pytest tests/test_event_creation.py -v -s

# With browser visible
pytest tests/test_event_creation.py -v -s --headed

# Specific test
pytest tests/test_event_creation.py::TestEventCreation::test_event_creation_minimal_flow -v -s
```

## 📚 Documentation

### Main Modules

| Module | Purpose |
|--------|---------|
| [EVENT_CREATION_GUIDE.md](EVENT_CREATION_GUIDE.md) | Comprehensive guide for event creation automation |
| `tests/test_event_creation.py` | Event creation test suite |
| `tests/pages/event_page.py` | Event Page Object Model |
| `tests/support/excel_handler.py` | Excel test data handler |

### Test Execution Options

```bash
# Run all tests with verbose output and print statements
pytest tests/ -v -s

# Run specific test file
pytest tests/test_event_creation.py -v -s

# Run specific test class
pytest tests/test_event_creation.py::TestEventCreation -v -s

# Run specific test method
pytest tests/test_event_creation.py::TestEventCreation::test_event_creation_minimal_flow -v -s

# Run with browser visible (headed mode)
pytest tests/ -v -s --headed

# Run with slower execution for visibility
pytest tests/ -v -s --headed --slow-mo=500

# Run with custom timeout
pytest tests/ -v -s --timeout=60

# Generate HTML report
pytest tests/ -v --html=report.html --self-contained-html

# Show test coverage
pytest tests/ --cov=tests --cov-report=html
```

## 🔑 Key Components

### Browser Setup (`browser_setup.py`)

Provides reusable functions for browser initialization:
- `launch_browser()` - Launch Chrome with custom settings
- `new_page()` - Create new page with optional viewport
- `start_playwright()` - Initialize Playwright

### Page Object Models (`tests/pages/`)

Each page is represented as a separate class:

- **LoginPage** - Handle login flow
- **DashboardPage** - Dashboard navigation
- **EventsPage** - Events listing
- **EventPage** - Event creation (NEW)

### Fixtures (`tests/conftest.py`)

Pytest fixtures for test setup:
- `browser` - Shared browser instance
- `page` - Individual test page (no viewport for full visibility)
- `playwright_context` - Playwright session

### App Flow (`tests/pages/app_flow.py`)

Reusable flow helpers:
- `login_and_open_events()` - Login and navigate to Events app

## 📋 Typical Workflow

```python
from tests.pages.app_flow import AppFlow
from tests.pages.event_page import EventPage

def test_create_event(page):
    # Setup
    app_flow = AppFlow(page)
    event_page = EventPage(page)
    
    # Login and navigate
    app_flow.login_and_open_events(
        username="user@example.com",
        password="password",
        login_url="https://example.com/login"
    )
    
    # Create event
    event_page.open_manage_event()
    event_page.click_add_new_event()
    event_page.fill_event_name("Event Name")
    event_page.select_start_date("2024-06-15")
    event_page.select_end_date("2024-06-17")
    event_page.select_level_of_event("National")
    event_page.select_mode_of_conduction("Hybrid")
    event_page.select_type_of_conduction("Conference")
    event_page.click_save()
    
    # Verify
    assert event_page.verify_event_creation_success()
```

## 🎨 Locator Strategy

All locators use stable, accessible strategies:

```python
# Role-based (most stable)
self.page.get_by_role("button", name="Save")

# Label-based (for form fields)
self.page.get_by_label("Event Name")

# Placeholder-based
self.page.get_by_placeholder("Search event")

# Text-based (with regex)
self.page.get_by_text(re.compile(r"Create Event", re.I))

# CSS selectors (as fallback)
self.page.locator("input[name=event_name]")
```

Avoided: `nth()` selectors (not stable across runs)

## 📊 Excel Integration

### Test Data Format

Create test cases in `test_data/EventTestCases.xlsx`:

```
| TestCaseID | EventName | StartDate | EndDate | Level | Mode | Type |
|------------|-----------|-----------|---------|-------|------|------|
| TC_001 | Summit 2024 | 2024-06-15 | 2024-06-17 | National | Hybrid | Conference |
| TC_002 | Workshop | 2024-07-01 | 2024-07-01 | Department | Online | Seminar |
```

### Result Tracking

Results are written back with formatting:

```
| TestCaseID | EventName | Result | ErrorMessage | Timestamp |
|------------|-----------|--------|--------------|-----------|
| TC_001 | Summit 2024 | ✓ PASS | | 2024-06-20 14:30:52 |
| TC_002 | Workshop | ✗ FAIL | Invalid date format | 2024-06-20 14:31:15 |
```

## 🛡️ Error Handling

Comprehensive error handling throughout the framework:

```python
# Timeout errors with clear messages
RuntimeError: Event Name field was not accessible within 10000ms

# Validation errors from forms
RuntimeError: Failed to select Level: [error details]

# Excel errors
RuntimeError: Failed to read test cases from Excel: [error details]
```

## 🔍 Debugging

### Enable Headed Mode

```bash
pytest tests/test_event_creation.py -v -s --headed
```

### Add Pauses Between Actions

```bash
pytest tests/test_event_creation.py -v -s --headed --slow-mo=500
```

### Use Playwright Inspector

```bash
playwright codegen https://your-app-url
```

### Take Manual Screenshots

```python
page.screenshot(path="screenshot.png")
```

## 📸 Screenshots on Failure

Failed tests automatically capture screenshots:

```
tests/screenshots/
├── TC_001_timeout_20240620_143052.png
├── TC_002_validation_error_20240620_143115.png
└── test_minimal_connection_20240620_143130.png
```

## ⚙️ Configuration

### Browser Options

Edit `browser_setup.py`:

```python
launch_browser(
    headless=False,
    slow_mo=50,
    args=["--start-maximized"],
)
```

### Page Viewport

Edit `tests/conftest.py`:

```python
context = browser.new_context(
    no_viewport=True,  # Full page visibility
    screen={"width": 1920, "height": 1080},
)
```

### Timeouts

In `tests/pages/event_page.py`:

```python
self.timeout = 15000        # 15 seconds for field operations
self.network_timeout = 20000  # 20 seconds for page load
```

## 🐛 Common Issues

### "Playwright not installed"
```bash
pip install playwright
playwright install chromium
```

### "openpyxl not installed"
```bash
pip install openpyxl
```

### "Excel file not found"
```bash
python tests/create_test_excel.py
```

### Tests timeout
1. Increase timeout values in the test file
2. Run in headed mode to diagnose
3. Check network speed and server response

### Fields not found
1. Use Playwright Inspector: `playwright codegen https://url`
2. Update locators in EventPage
3. Test with minimal test first

## 📈 Maintenance

### Regular Updates

- Check for Playwright updates: `pip install --upgrade playwright`
- Review test data quarterly
- Update locators if UI changes
- Monitor for deprecation warnings

### Performance Optimization

- Reuse browser instances (already done via fixtures)
- Run tests in parallel (pytest-xdist)
- Cache test data
- Reduce screenshot resolution on success

## 🔐 Security

### Best Practices

- ✓ Use environment variables for credentials
- ✓ Never commit passwords to version control
- ✓ Use separate test accounts
- ✓ Rotate credentials regularly
- ✓ Review screenshots for sensitive data

```bash
# Set environment variables
$env:TEST_USERNAME = "user@example.com"
$env:TEST_PASSWORD = "secure_password"
```

## 📞 Support & Troubleshooting

1. **Check Logs** - Run tests with `-v -s` for verbose output
2. **Review Screenshots** - Check `tests/screenshots/` for failures
3. **Enable Headed Mode** - Run with `--headed` to see what's happening
4. **Use Playwright Inspector** - Debug locators interactively
5. **Check Documentation** - See [EVENT_CREATION_GUIDE.md](EVENT_CREATION_GUIDE.md)

## 📝 Contributing

To add new tests:

1. Create new page object in `tests/pages/`
2. Add reusable methods following existing patterns
3. Create test file in `tests/`
4. Update documentation
5. Test thoroughly with both headed and headless modes

## 📄 License

Private - Internal Use Only

## 📚 Resources

- [Playwright Documentation](https://playwright.dev/python/)
- [Pytest Guide](https://docs.pytest.org/)
- [Page Object Model Pattern](https://wiki.saucelabs.com/display/TESTCX/Page+Object+Model)

---

**Framework Version**: 1.0  
**Last Updated**: 2024  
**Status**: Production Ready ✓

For detailed Event Creation automation guide, see [EVENT_CREATION_GUIDE.md](EVENT_CREATION_GUIDE.md)
