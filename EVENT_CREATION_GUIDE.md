# Event Creation Automation - Implementation Guide

This guide explains the Event Creation automation framework for the Events application.

## 📋 Overview

The Event Creation automation implements a comprehensive test suite for creating events in the Events application. It includes:

- **Page Object Model (POM)** for Event management
- **Reusable methods** for all event form fields
- **Excel-based test data** management
- **Automated result tracking** with PASS/FAIL status
- **Screenshot capture** on failures
- **Validation and error handling**
- **Production-ready code** with comprehensive comments

## 📁 Project Structure

```
ai-qa-automation/
├── browser_setup.py                 # Browser configuration and launch
├── tests/
│   ├── conftest.py                  # Pytest fixtures and configuration
│   ├── test_login.py                # Login automation tests
│   ├── test_event_creation.py       # Event creation tests (NEW)
│   ├── create_test_excel.py         # Excel file generator (NEW)
│   ├── pages/
│   │   ├── login_page.py            # Login Page Object Model
│   │   ├── dashboard_page.py        # Dashboard Page Object Model
│   │   ├── events_page.py           # Events listing Page Object Model
│   │   └── event_page.py            # Event creation Page Object Model (NEW)
│   ├── support/
│   │   ├── __init__.py
│   │   └── excel_handler.py         # Excel utility for test data (NEW)
│   └── screenshots/                 # Failure screenshots directory (auto-created)
├── test_data/                       # Test data directory (NEW)
│   └── EventTestCases.xlsx          # Test cases and results (auto-generated)
└── venv/                            # Python virtual environment
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Activate virtual environment
cd ai-qa-automation
.\venv\Scripts\Activate.ps1

# Install required packages
pip install playwright openpyxl
playwright install chromium
```

### 2. Generate Test Data Excel File

```bash
# Create sample Excel file with test cases
python tests/create_test_excel.py
```

This creates `test_data/EventTestCases.xlsx` with:
- **EventCases sheet**: Sample test cases for event creation
- **Results sheet**: Where test results will be written

### 3. Customize Test Data

Open `test_data/EventTestCases.xlsx` and modify the test cases in the "EventCases" sheet:

| Column | Format | Example |
|--------|--------|---------|
| TestCaseID | Text | TC_001 |
| EventName | Text | Annual Tech Summit 2024 |
| StartDate | YYYY-MM-DD | 2024-06-15 |
| EndDate | YYYY-MM-DD | 2024-06-17 |
| Level | Text | National, College, Department |
| Mode | Text | Online, Offline, Hybrid |
| Type | Text | Conference, Seminar, Workshop, etc. |
| Description | Text | Test case description |

### 4. Update Test Credentials

Set environment variables or update in `test_event_creation.py`:

```python
TEST_USERNAME = "faculty@mitaoe.in"
TEST_PASSWORD = "faculty#mitaoe"
LOGIN_URL = "https://accreditation.studiumtech.in/login"
```

Or via environment variables:

```bash
$env:TEST_USERNAME = "your_username"
$env:TEST_PASSWORD = "your_password"
$env:LOGIN_URL = "https://your-url/login"
```

### 5. Run Tests

```bash
# Run all event creation tests
pytest tests/test_event_creation.py -v -s

# Run only the main test with Excel data
pytest tests/test_event_creation.py::TestEventCreation::test_event_creation_with_excel_data -v -s

# Run minimal test (no Excel required)
pytest tests/test_event_creation.py::TestEventCreation::test_event_creation_minimal_flow -v -s

# Run validation test
pytest tests/test_event_creation.py::TestEventCreation::test_event_creation_validation_errors -v -s

# Run with browser visible
pytest tests/test_event_creation.py -v -s --headed

# Run with slower execution for visibility
pytest tests/test_event_creation.py -v -s --headed --slow-mo=500
```

## 📖 Implementation Details

### EventPage Class (pages/event_page.py)

The `EventPage` class provides all methods needed for event creation automation:

#### Navigation Methods

```python
event_page.open_manage_event()        # Navigate to Manage Event page
event_page.click_add_new_event()      # Click Add New Event button
```

#### Form Field Methods

```python
event_page.fill_event_name("Event Name")
event_page.select_start_date("2024-06-15")
event_page.select_end_date("2024-06-17")
event_page.select_level_of_event("National")
event_page.select_mode_of_conduction("Hybrid")
event_page.select_type_of_conduction("Conference")
event_page.click_save()
```

#### Verification Methods

```python
success = event_page.verify_event_creation_success()
errors = event_page.get_validation_errors()
message = event_page.get_success_message()
found = event_page.search_event("Event Name")
```

#### Utility Methods

```python
event_page.take_screenshot("filename.png")
```

### Stable Locator Strategies

All methods use robust locator strategies that work with various UI frameworks:

- ✓ `get_by_role()` - ARIA roles for accessibility
- ✓ `get_by_label()` - Form labels
- ✓ `get_by_text()` - Text content (case-insensitive regex)
- ✓ `locator()` - CSS selectors with flexible patterns
- ✗ Avoided `nth()` selectors - not stable

### Test Data Format

The test cases are read from Excel with this structure:

```python
{
    "TestCaseID": "TC_001",
    "EventName": "Annual Tech Summit 2024",
    "StartDate": "2024-06-15",
    "EndDate": "2024-06-17",
    "Level": "National",
    "Mode": "Hybrid",
    "Type": "Conference",
    "Description": "...",
    "_row_number": 2  # Auto-populated by handler
}
```

### Excel Result Writing

Results are automatically written back to Excel with:

- **✓ PASS** - Green background, white text
- **✗ FAIL** - Red background, white text
- **Error Message** - Detailed error description
- **Timestamp** - When the test executed

## 🔍 Test Cases

### Main Test: `test_event_creation_with_excel_data`

This is the primary test that:

1. Reads all test cases from Excel
2. Logs in to the application
3. Navigates to Events app → Manage Event
4. For each test case:
   - Creates unique event name (with timestamp to avoid duplicates)
   - Fills all form fields
   - Saves the event
   - Verifies success
   - Takes screenshot on failure
5. Writes all results back to Excel
6. Reports summary of passed/failed tests

### Minimal Test: `test_event_creation_minimal_flow`

A standalone test that doesn't require Excel:
- Uses hardcoded values
- Good for quick validation and debugging
- Useful when Excel is not available

### Validation Test: `test_event_creation_validation_errors`

Tests form validation by:
- Attempting to save without filling fields
- Verifying error messages appear
- Validating required field handling

## 🛡️ Error Handling

The framework handles multiple error scenarios:

### 1. Timeout Errors
```
RuntimeError: [Field Name] was not accessible within [timeout]ms
```
**Action**: Increase timeout or check element visibility

### 2. Validation Errors
```
RuntimeError: Failed to [action]: [detailed reason]
```
**Action**: Check field locators or application UI changes

### 3. Excel Errors
```
RuntimeError: Failed to read test cases from Excel
```
**Action**: Verify file exists, install openpyxl, check sheet names

### 4. Assertion Errors
```
AssertionError: All tests failed. Check logs and screenshots.
```
**Action**: Review screenshots in `tests/screenshots/` directory

## 📸 Screenshots on Failure

When a test fails, a screenshot is automatically saved:

```
tests/screenshots/
├── TC_001_Event_creation_not_verified_20240620_143052.png
├── TC_002_EventPage_error_Connection_20240620_143115.png
└── test_validation_No_validation_20240620_143130.png
```

Filename format: `{test_name}_{error_snippet}_{timestamp}.png`

## 🔧 Customization Guide

### Adding New Event Fields

1. Add method to `EventPage` class:
```python
def fill_custom_field(self, value: str, timeout: int = None) -> None:
    """Fill the custom field."""
    timeout = timeout or self.timeout
    try:
        field = self.page.get_by_label("Custom Field")
        field.wait_for(state="visible", timeout=timeout)
        field.fill(value)
    except PlaywrightTimeoutError as exc:
        raise RuntimeError(f"Custom field not found: {exc}") from exc
```

2. Update test to use new method:
```python
event_page.fill_custom_field(test_case["CustomField"])
```

3. Add new column to Excel sheet

### Modifying Locators

If UI changes and existing locators fail:

1. Use Playwright Inspector to find new locators:
```bash
playwright codegen https://your-app-url
```

2. Update the corresponding method in `EventPage`

3. Test with minimal test first:
```bash
pytest tests/test_event_creation.py::TestEventCreation::test_event_creation_minimal_flow
```

### Changing Test Credentials

Option 1 - Environment variables:
```bash
$env:TEST_USERNAME = "new_user@example.com"
```

Option 2 - Edit test file:
```python
TEST_USERNAME = "new_user@example.com"
TEST_PASSWORD = "new_password"
```

## 📊 Expected Results

After running tests successfully:

1. **Console Output**:
```
[TC_001] Logging in and navigating to Events app...
[TC_001] Opening Manage Event page...
[TC_001] Clicking Add New Event button...
[TC_001] Filling event form with data...
[TC_001] Saving event...
[TC_001] Verifying event creation success...
[TC_001] ✓ Event created successfully: Annual_Tech_Summit_2024_20240620_143052

...

Test Summary: 4/5 passed
```

2. **Excel Results**:
- Column "Result" shows ✓ PASS or ✗ FAIL
- Column "ErrorMessage" shows error details for failed tests
- Column "Timestamp" shows when test executed

3. **Screenshots**:
- Created only for failed tests
- Located in `tests/screenshots/` directory
- Named with test ID and timestamp

## 🐛 Troubleshooting

### Issue: "Excel file not found"

**Solution**: 
```bash
python tests/create_test_excel.py
```

### Issue: "openpyxl not installed"

**Solution**:
```bash
pip install openpyxl
```

### Issue: "Playwright not installed"

**Solution**:
```bash
pip install playwright
playwright install chromium
```

### Issue: Login fails

**Solution**:
1. Check credentials in test file
2. Verify login URL is correct
3. Run test in headed mode to see what's happening:
```bash
pytest tests/test_login.py -v -s --headed
```

### Issue: Form fields not found

**Solution**:
1. Run test with --headed to see the page
2. Use Playwright Inspector:
```bash
playwright codegen https://your-app-url
```
3. Update locators in EventPage methods
4. Test with minimal test first

### Issue: Tests timeout

**Solution**:
1. Increase timeout values in test file
2. Check network speed and server response
3. Add more waits between actions

## 🚦 Best Practices

### ✓ Do's

- ✓ Use unique event names (timestamps included automatically)
- ✓ Validate test data before running tests
- ✓ Review failure screenshots
- ✓ Keep timeouts reasonable (10-20 seconds typical)
- ✓ Run minimal test first for quick validation
- ✓ Check Excel results after each test run

### ✗ Don'ts

- ✗ Don't hardcode sensitive credentials
- ✗ Don't disable error handling
- ✗ Don't use nth() selectors for robustness
- ✗ Don't ignore failure screenshots
- ✗ Don't run tests without cleanup between runs

## 📝 Maintenance

### Regular Tasks

1. **Update locators** if UI changes
   - Use Playwright codegen
   - Test with minimal test
   - Update EventPage methods

2. **Review test data** quarterly
   - Add new test cases for new scenarios
   - Remove obsolete test cases
   - Keep data realistic and maintainable

3. **Check for deprecations**
   - Update Playwright and dependencies regularly
   - Monitor API changes

## 📚 Additional Resources

- [Playwright Documentation](https://playwright.dev/python/)
- [Pytest Documentation](https://docs.pytest.org/)
- [openpyxl Documentation](https://openpyxl.readthedocs.io/)

## ✅ Verification Checklist

Before deploying to production, verify:

- [ ] All tests pass with Excel data
- [ ] Minimal test runs successfully
- [ ] Validation test detects errors
- [ ] Screenshots capture failures properly
- [ ] Excel results are written correctly
- [ ] No hardcoded credentials in code
- [ ] Error messages are clear and actionable
- [ ] Timeout values are appropriate
- [ ] Browser launches with correct settings
- [ ] Virtual environment is properly configured

## 📞 Support

For issues or questions:

1. Check troubleshooting section above
2. Review failure screenshots
3. Run tests in headed mode: `pytest ... --headed`
4. Check pytest logs: `pytest ... -v --tb=short`
5. Enable Playwright tracing for detailed debugging

---

**Framework Version**: 1.0
**Last Updated**: 2024
**Author**: AI QA Automation Team
