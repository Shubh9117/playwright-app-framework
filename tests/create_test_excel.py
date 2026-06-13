"""Generate the EventTestCases.xlsx file with all 31 EVT_CRE test cases.

Usage:
    python tests/create_test_excel.py

Creates test_data/EventTestCases.xlsx with two sheets:
  • TestCases  – all 31 test cases with full metadata and test data
  • Results    – pre-populated TC_IDs ready for PASS/FAIL result writing
"""

import sys
from pathlib import Path

try:
    import openpyxl
    from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
except ImportError:
    print("Error: openpyxl is required.  Install with: pip install openpyxl")
    sys.exit(1)


# ==================== Styles ====================

HEADER_FILL  = PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid")
HEADER_FONT  = Font(color="FFFFFF", bold=True, size=11)
HEADER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)

P1_FILL = PatternFill(start_color="FFE699", end_color="FFE699", fill_type="solid")
P2_FILL = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
P3_FILL = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")

BORDER = Border(
    left=Side(style="thin"), right=Side(style="thin"),
    top=Side(style="thin"),  bottom=Side(style="thin"),
)
DATA_ALIGN  = Alignment(horizontal="left",   vertical="center", wrap_text=True)
CENTER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)


# ==================== Test Case Data ====================
#
# Columns:
#  TC_ID | Scenario | TestType | Priority | EventName | StartDate | StartTime
#        | EndDate  | EndTime  | Level    | Mode      | Type      | ExpectedResult
#
# Date format: DD/MM/YYYY  (matches default Indian locale in MUI DateTimePicker)
# Change to MM/DD/YYYY if the app uses US locale.

TEST_CASES = [
    # --- P1 Functional ---
    (
        "EVT_CRE_001", "Create event with valid details",
        "Functional", "P1",
        "Tech Summit 2025", "15/07/2025", "09:00 AM", "17/07/2025", "05:00 PM",
        "National", "Offline", "Workshop",
        "Event should be created successfully",
    ),
    (
        "EVT_CRE_002", "Open modal via Add New Event button",
        "Functional", "P1",
        "N/A", "N/A", "N/A", "N/A", "N/A",
        "N/A", "N/A", "N/A",
        "Event creation modal/dialog should open",
    ),
    (
        "EVT_CRE_003", "Enter valid event name",
        "Functional", "P1",
        "Valid Event Name Test", "N/A", "N/A", "N/A", "N/A",
        "N/A", "N/A", "N/A",
        "Event Name field should accept the value",
    ),
    (
        "EVT_CRE_004", "Enter start date and time",
        "Functional", "P1",
        "N/A", "15/07/2025", "09:00 AM", "N/A", "N/A",
        "N/A", "N/A", "N/A",
        "Start Date & Time field should accept the value",
    ),
    (
        "EVT_CRE_005", "Enter end date and time",
        "Functional", "P1",
        "N/A", "15/07/2025", "09:00 AM", "17/07/2025", "05:00 PM",
        "N/A", "N/A", "N/A",
        "End Date & Time field should accept the value",
    ),
    (
        "EVT_CRE_006", "End date/time must be after start date/time",
        "Validation", "P1",
        "EndDate Test", "15/07/2025", "09:00 AM", "17/07/2025", "05:00 PM",
        "National", "Offline", "Workshop",
        "Event should be created successfully when end > start",
    ),
    (
        "EVT_CRE_007", "Select Level of Event = National",
        "Functional", "P1",
        "N/A", "N/A", "N/A", "N/A", "N/A",
        "National", "N/A", "N/A",
        "National should be selected in Level dropdown",
    ),
    (
        "EVT_CRE_008", "Select Mode of Conduction = Offline",
        "Functional", "P1",
        "N/A", "N/A", "N/A", "N/A", "N/A",
        "N/A", "Offline", "N/A",
        "Offline should be selected in Mode dropdown",
    ),
    (
        "EVT_CRE_009", "Select Type of Conduction = Workshop",
        "Functional", "P1",
        "N/A", "N/A", "N/A", "N/A", "N/A",
        "N/A", "N/A", "Workshop",
        "Workshop should be selected in Type dropdown",
    ),
    (
        "EVT_CRE_010", "Verify event saved successfully",
        "Functional", "P1",
        "Save Verify Test", "15/07/2025", "09:00 AM", "17/07/2025", "05:00 PM",
        "National", "Offline", "Workshop",
        "Success message/toast should appear after save",
    ),
    (
        "EVT_CRE_011", "Verify created event visible in listing",
        "Functional", "P1",
        "Listing Verify Test", "15/07/2025", "09:00 AM", "17/07/2025", "05:00 PM",
        "National", "Offline", "Workshop",
        "Event should appear in the Manage Events listing",
    ),
    # --- P1 Validation ---
    (
        "EVT_CRE_012", "Create event without Event Name",
        "Validation", "P1",
        "(blank)", "15/07/2025", "09:00 AM", "17/07/2025", "05:00 PM",
        "National", "Offline", "Workshop",
        "Validation error should appear for blank Event Name",
    ),
    (
        "EVT_CRE_013", "Create event without Start Date",
        "Validation", "P1",
        "No Start Date Event", "(blank)", "(blank)", "17/07/2025", "05:00 PM",
        "National", "Offline", "Workshop",
        "Validation error should appear for blank Start Date",
    ),
    (
        "EVT_CRE_014", "Create event without End Date",
        "Validation", "P1",
        "No End Date Event", "15/07/2025", "09:00 AM", "(blank)", "(blank)",
        "National", "Offline", "Workshop",
        "Validation error should appear for blank End Date",
    ),
    (
        "EVT_CRE_015", "End Date earlier than Start Date",
        "Validation", "P1",
        "Invalid Dates Event", "15/07/2025", "09:00 AM", "10/07/2025", "09:00 AM",
        "National", "Offline", "Workshop",
        "System should prevent saving – End Date < Start Date",
    ),
    # --- P2 ---
    (
        "EVT_CRE_016", "Verify academic year display from dates",
        "Validation", "P2",
        "AY Display Test", "15/07/2025", "09:00 AM", "17/07/2025", "05:00 PM",
        "National", "Offline", "Workshop",
        "Academic Year label should auto-populate based on dates",
    ),
    (
        "EVT_CRE_017", "Academic year example: AY 2025-26",
        "Validation", "P3",
        "AY 2025-26 Example", "07/07/2025", "09:00 AM", "30/06/2026", "05:00 PM",
        "National", "Offline", "Workshop",
        "AY label should show '2025-26' for dates Jul 2025 – Jun 2026",
    ),
    (
        "EVT_CRE_018", "Create duplicate event",
        "Negative", "P2",
        "DuplicateEvent_AutoTest", "15/07/2025", "09:00 AM", "17/07/2025", "05:00 PM",
        "National", "Offline", "Workshop",
        "Duplicate validation message should appear",
    ),
    (
        "EVT_CRE_019", "Verify Level of Event dropdown options",
        "UI", "P2",
        "N/A", "N/A", "N/A", "N/A", "N/A",
        "N/A", "N/A", "N/A",
        "All level options visible: Local, National, International, State, Regional, Intra-International",
    ),
    (
        "EVT_CRE_020", "Verify Mode of Conduction dropdown options",
        "UI", "P2",
        "N/A", "N/A", "N/A", "N/A", "N/A",
        "N/A", "N/A", "N/A",
        "All mode options visible: Online, Offline, Hybrid",
    ),
    (
        "EVT_CRE_021", "Verify Type of Conduction dropdown options",
        "UI", "P2",
        "N/A", "N/A", "N/A", "N/A", "N/A",
        "N/A", "N/A", "N/A",
        "All 12 type options visible",
    ),
    (
        "EVT_CRE_022", "Verify calendar popup functionality",
        "UI", "P3",
        "N/A", "N/A", "N/A", "N/A", "N/A",
        "N/A", "N/A", "N/A",
        "Calendar popup should open when Start Date field is clicked",
    ),
    (
        "EVT_CRE_023", "Verify page responsive layout",
        "UI/UX", "P3",
        "N/A", "N/A", "N/A", "N/A", "N/A",
        "N/A", "N/A", "N/A",
        "Modal layout should remain stable at 768px and 1280px viewports",
    ),
    (
        "EVT_CRE_024", "Verify Save button visibility",
        "UI", "P3",
        "N/A", "N/A", "N/A", "N/A", "N/A",
        "N/A", "N/A", "N/A",
        "Save button should be visible and enabled inside the modal",
    ),
    (
        "EVT_CRE_025", "Create event with special characters in name",
        "Negative", "P2",
        "!@#$%^&* Event Test 2025", "15/07/2025", "09:00 AM", "17/07/2025", "05:00 PM",
        "National", "Offline", "Workshop",
        "Proper validation or sanitisation should occur",
    ),
    (
        "EVT_CRE_026", "Create event with long Event Name (260 chars)",
        "Edge", "P2",
        "LongNameEvent " + "X" * 246, "15/07/2025", "09:00 AM", "17/07/2025", "05:00 PM",
        "National", "Offline", "Workshop",
        "System should handle long name (save or reject gracefully)",
    ),
    (
        "EVT_CRE_027", "Verify success message after save",
        "Functional", "P2",
        "SuccessMsg Test", "15/07/2025", "09:00 AM", "17/07/2025", "05:00 PM",
        "National", "Offline", "Workshop",
        "Success notification/toast should appear after saving",
    ),
    (
        "EVT_CRE_028", "Verify search functionality",
        "Functional", "P3",
        "SearchTest Event", "15/07/2025", "09:00 AM", "17/07/2025", "05:00 PM",
        "National", "Offline", "Workshop",
        "Search should return matching event by name",
    ),
    (
        "EVT_CRE_029", "Verify date filter functionality",
        "Functional", "P3",
        "N/A", "15/07/2025", "N/A", "17/07/2025", "N/A",
        "N/A", "N/A", "N/A",
        "Date filter should show only events in the selected range",
    ),
    (
        "EVT_CRE_030", "Verify multiple rapid Save clicks",
        "Edge", "P2",
        "RapidSave Test", "15/07/2025", "09:00 AM", "17/07/2025", "05:00 PM",
        "National", "Offline", "Workshop",
        "Only one event should be created despite multiple rapid clicks",
    ),
    (
        "EVT_CRE_031", "Verify data loading without throttling",
        "Functional", "P2",
        "N/A", "N/A", "N/A", "N/A", "N/A",
        "N/A", "N/A", "N/A",
        "Manage Events page should load within 15 seconds",
    ),
]

TESTCASES_HEADERS = [
    "TC_ID", "Scenario", "TestType", "Priority",
    "EventName", "StartDate", "StartTime", "EndDate", "EndTime",
    "Level", "Mode", "Type", "ExpectedResult",
]

RESULTS_HEADERS = [
    "TC_ID", "Scenario", "Priority", "Result", "ActualResult", "ErrorMessage", "Timestamp",
]

PRIORITY_FILL_MAP = {"P1": P1_FILL, "P2": P2_FILL, "P3": P3_FILL}


def _write_header_row(ws, headers: list) -> None:
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.value = h
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = HEADER_ALIGN
        cell.border = BORDER
    ws.row_dimensions[1].height = 28


def _write_data_row(ws, row_idx: int, values: tuple, priority: str) -> None:
    fill = PRIORITY_FILL_MAP.get(priority, P2_FILL)
    for col_idx, value in enumerate(values, start=1):
        cell = ws.cell(row=row_idx, column=col_idx)
        cell.value = value
        cell.fill = fill
        cell.font = Font(size=10)
        cell.alignment = DATA_ALIGN if col_idx in (2, 13) else CENTER_ALIGN
        cell.border = BORDER


# ==================== Category Test Cases ====================

CATEGORY_CASES = [
    ("EVT_CAT_001", "Category tab visible on event edit page",    "Functional", "P1", "Navigate to event URL and verify Event Category tab exists"),
    ("EVT_CAT_002", "Accordion sections visible on Category tab", "Functional", "P1", "At least one accordion section should be present"),
    ("EVT_CAT_003", "Expand first collapsed accordion",           "Functional", "P1", "Clicking a collapsed accordion should expand it and show checkboxes"),
    ("EVT_CAT_004", "Select a subcategory checkbox",              "Functional", "P1", "First available checkbox should become checked when clicked"),
    ("EVT_CAT_005", "Deselect a subcategory checkbox",            "Functional", "P1", "A checked checkbox should uncheck when clicked again"),
    ("EVT_CAT_006", "Save with one category selected",            "Functional", "P1", "Success notification should appear after saving a selection"),
    ("EVT_CAT_007", "Expand all accordions",                      "Functional", "P1", "All accordion sections should expand with no collapsed sections remaining"),
    ("EVT_CAT_008", "Select multiple subcategories",              "Functional", "P1", "Multiple checkboxes should all remain checked after selection"),
    ("EVT_CAT_009", "Save multiple category selections",          "Functional", "P1", "Multiple categories saved should show success notification"),
    ("EVT_CAT_010", "Categories persist after page reload",       "Functional", "P1", "Checked categories should still be checked after reloading the page"),
    ("EVT_CAT_011", "Deselect all and save",                      "Functional", "P2", "Clearing all selections and saving should succeed without error"),
    ("EVT_CAT_012", "Collapse an expanded accordion",             "UI",         "P2", "Clicking an expanded accordion should collapse it"),
    ("EVT_CAT_013", "Navigate Details tab and back to Category",  "Functional", "P2", "Tab switching should work; Category tab reloads correctly"),
    ("EVT_CAT_014", "All 5 tabs visible on event page",           "UI",         "P2", "Category, Details, Involvement, Alignment, Report tabs present"),
    ("EVT_CAT_015", "Save button visible and enabled",            "UI",         "P2", "Save button on Category tab is visible and clickable"),
]

# ==================== Edit Test Cases ====================

EDIT_CASES = [
    ("EVT_EDT_001", "Open event for editing via Action button",     "Functional", "P1", "Action/Edit button should navigate to the event edit page"),
    ("EVT_EDT_002", "All 5 tabs visible on edit page",              "UI",         "P1", "All 5 event tabs should be present on the edit page"),
    ("EVT_EDT_003", "Navigate to Event Details tab",                "Functional", "P1", "Event Details tab should show the Event Name field"),
    ("EVT_EDT_004", "Edit event name and save",                     "Functional", "P1", "Updating event name should save successfully"),
    ("EVT_EDT_005", "Edit Level of Event and save",                 "Functional", "P1", "Changing Level dropdown should save successfully"),
    ("EVT_EDT_006", "Edit Mode of Conduction and save",             "Functional", "P1", "Changing Mode dropdown should save successfully"),
    ("EVT_EDT_007", "Edit Type of Conduction and save",             "Functional", "P1", "Changing Type dropdown should save successfully"),
    ("EVT_EDT_008", "Edit with blank name - validation error",      "Validation", "P1", "Blank Event Name should trigger a validation error"),
    ("EVT_EDT_009", "Success toast appears after valid edit",       "Functional", "P1", "Success notification must appear after saving a valid edit"),
    ("EVT_EDT_010", "Edit details then select category",            "Functional", "P1", "Editing details and then selecting a category should both save"),
    ("EVT_EDT_011", "Edit End Date and save",                       "Functional", "P2", "Changing End Date to a later date should save successfully"),
    ("EVT_EDT_012", "Updated name visible in listing",              "Functional", "P2", "Edited event name should appear in the Manage Events listing"),
    ("EVT_EDT_013", "Navigate to Event Involvement tab",            "UI",         "P2", "Involvement tab should be reachable from the edit page"),
    ("EVT_EDT_014", "Navigate to Event Alignment tab",              "UI",         "P2", "Alignment tab should be reachable from the edit page"),
    ("EVT_EDT_015", "Navigate to Event Report tab",                 "UI",         "P3", "Report tab should be reachable from the edit page"),
]


# ==================== Sheet builder helpers ====================

def _build_testcases_sheet(wb, title: str, cases: list, headers: list, col_widths: list) -> None:
    ws = wb.create_sheet(title)
    _write_header_row(ws, headers)
    for row_idx, tc in enumerate(cases, start=2):
        priority = tc[3]
        _write_data_row(ws, row_idx, tc, priority)
    for col_idx, width in enumerate(col_widths, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = width
    ws.freeze_panes = "A2"


def _build_results_sheet(wb, title: str, cases: list) -> None:
    ws = wb.create_sheet(title)
    _write_header_row(ws, RESULTS_HEADERS)
    for row_idx, tc in enumerate(cases, start=2):
        tc_id, scenario, priority = tc[0], tc[1], tc[3]
        fill = PRIORITY_FILL_MAP.get(priority, P2_FILL)
        for col_idx, value in enumerate([tc_id, scenario, priority, "", "", "", ""], start=1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.value = value
            cell.fill = fill
            cell.font = Font(size=10)
            cell.alignment = CENTER_ALIGN
            cell.border = BORDER
    result_widths = [14, 55, 9, 12, 35, 40, 20]
    for col_idx, width in enumerate(result_widths, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = width
    ws.freeze_panes = "A2"


CATEGORY_HEADERS = ["TC_ID", "Scenario", "TestType", "Priority", "ExpectedResult"]
EDIT_HEADERS     = ["TC_ID", "Scenario", "TestType", "Priority", "ExpectedResult"]
DETAILS_HEADERS  = ["TC_ID", "Scenario", "TestType", "Priority", "ExpectedResult"]

# ==================== Details Test Cases ====================

DETAILS_CASES = [
    ("EVT_DET_001", "All Event Details tab sections visible",           "Functional", "P1", "Venue, Sponsored Agency, Resource Person, Brief Desc, Outcome, Documents, Geotagged sections and Save button must all be visible"),
    ("EVT_DET_002", "Venue field accepts valid text input",             "Functional", "P1", "Venue field should accept and retain the entered text"),
    ("EVT_DET_003", "Fill venue and save successfully",                 "Functional", "P1", "Saving with a venue value should show a success notification"),
    ("EVT_DET_004", "Add sponsored agency with name and amount",        "Functional", "P1", "Saving sponsored agency name and amount should succeed"),
    ("EVT_DET_005", "Add resource person with all fields",              "Functional", "P1", "Saving resource person name, designation, and affiliation should succeed"),
    ("EVT_DET_006", "Brief description rich-text editor is visible",    "UI",         "P1", "The ProseMirror/TipTap editor should be visible on the Event Details tab"),
    ("EVT_DET_007", "Outcome of Event dropdown shows options",          "Functional", "P1", "Clicking the Outcome dropdown should reveal selectable options"),
    ("EVT_DET_008", "Fill all details fields and save",                 "Functional", "P1", "Venue + sponsored agency + resource person + brief desc saved together should succeed"),
    ("EVT_DET_009", "Add second sponsored agency row",                  "Functional", "P2", "Clicking '+' in Sponsored Agency section should add a new input row"),
    ("EVT_DET_010", "Delete a sponsored agency row",                    "Functional", "P2", "Clicking the trash/delete button on a sponsored agency row should remove it"),
    ("EVT_DET_011", "Add second resource person row",                   "Functional", "P2", "Clicking '+' in Resource Person section should add a new input row"),
    ("EVT_DET_012", "Delete a resource person row",                     "Functional", "P2", "Clicking the trash/delete button on a resource person row should remove it"),
    ("EVT_DET_013", "Geotagged image name field is fillable",           "Functional", "P2", "The image name input in Geotagged Images section should accept text"),
    ("EVT_DET_014", "Venue data persists after save and page reload",   "Functional", "P2", "A saved venue value should remain after reloading the event edit page"),
    ("EVT_DET_015", "Documents section visible and Save button enabled","UI",         "P2", "Add Relevant Documents section visible; Save button visible and not disabled"),
]


def create_event_test_excel() -> None:
    wb = openpyxl.Workbook()

    # ==================== TestCases Sheet (EVT_CRE) ====================
    ws_tc = wb.active
    ws_tc.title = "TestCases"

    _write_header_row(ws_tc, TESTCASES_HEADERS)

    for row_idx, tc in enumerate(TEST_CASES, start=2):
        priority = tc[3]
        _write_data_row(ws_tc, row_idx, tc, priority)

    col_widths = [14, 40, 12, 9, 30, 13, 11, 13, 11, 14, 10, 22, 45]
    for col_idx, width in enumerate(col_widths, start=1):
        ws_tc.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = width
    ws_tc.freeze_panes = "A2"

    # ==================== Results Sheet (EVT_CRE) ====================
    ws_res = wb.create_sheet("Results")
    _write_header_row(ws_res, RESULTS_HEADERS)
    for row_idx, tc in enumerate(TEST_CASES, start=2):
        tc_id, scenario, _, priority = tc[0], tc[1], tc[2], tc[3]
        fill = PRIORITY_FILL_MAP.get(priority, P2_FILL)
        for col_idx, value in enumerate([tc_id, scenario, priority, "", "", "", ""], start=1):
            cell = ws_res.cell(row=row_idx, column=col_idx)
            cell.value = value
            cell.fill = fill
            cell.font = Font(size=10)
            cell.alignment = CENTER_ALIGN
            cell.border = BORDER
    result_widths = [14, 40, 9, 12, 35, 40, 20]
    for col_idx, width in enumerate(result_widths, start=1):
        ws_res.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = width
    ws_res.freeze_panes = "A2"

    # ==================== Category Sheets (EVT_CAT) ====================
    _build_testcases_sheet(wb, "CategoryTestCases", CATEGORY_CASES, CATEGORY_HEADERS,
                           [14, 55, 12, 9, 55])
    _build_results_sheet(wb, "CategoryResults", CATEGORY_CASES)

    # ==================== Edit Sheets (EVT_EDT) ====================
    _build_testcases_sheet(wb, "EditTestCases", EDIT_CASES, EDIT_HEADERS,
                           [14, 55, 12, 9, 55])
    _build_results_sheet(wb, "EditResults", EDIT_CASES)

    # ==================== Details Sheets (EVT_DET) ====================
    _build_testcases_sheet(wb, "DetailsTestCases", DETAILS_CASES, DETAILS_HEADERS,
                           [14, 55, 12, 9, 70])
    _build_results_sheet(wb, "DetailsResults", DETAILS_CASES)

    # ==================== Save ====================
    output_path = Path(__file__).parent.parent / "test_data" / "EventTestCases.xlsx"
    output_path.parent.mkdir(exist_ok=True)
    wb.save(output_path)

    print("DONE: EventTestCases.xlsx created/updated successfully")
    print(f"  Location        : {output_path}")
    print(f"  TestCases       : {len(TEST_CASES)} rows  (EVT_CRE)")
    print(f"  Results         : {len(TEST_CASES)} rows")
    print(f"  CategoryTestCases: {len(CATEGORY_CASES)} rows  (EVT_CAT)")
    print(f"  CategoryResults  : {len(CATEGORY_CASES)} rows")
    print(f"  EditTestCases    : {len(EDIT_CASES)} rows  (EVT_EDT)")
    print(f"  EditResults      : {len(EDIT_CASES)} rows")
    print(f"  DetailsTestCases : {len(DETAILS_CASES)} rows  (EVT_DET)")
    print(f"  DetailsResults   : {len(DETAILS_CASES)} rows")
    print()
    print("Run tests:")
    print("  pytest tests/test_event_creation.py -v -s --headed")
    print("  pytest tests/test_event_category.py -v -s --headed")
    print("  pytest tests/test_event_edit.py     -v -s --headed")
    print("  pytest tests/test_event_details.py  -v -s --headed")
    print("  pytest tests/ -v -s --headed  (all tests)")


if __name__ == "__main__":
    create_event_test_excel()
