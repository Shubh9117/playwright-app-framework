"""Dynamic timestamped Excel report generator.

Creates a new Event_Test_Report_YYYY-MM-DD_HH-MM-AM/PM.xlsx each run.

Columns:
  Test Case Name | Module | Action Performed | Expected Result |
  Actual Result  | Status | Failure Reason   | Execution Time (s) |
  Screenshot Path | Timestamp
"""
from datetime import datetime
from pathlib import Path

from utils.logger import get_logger

log = get_logger(__name__)

try:
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    _HAS_OPENPYXL = True
except ImportError:
    _HAS_OPENPYXL = False

_HEADERS = [
    "Test Case Name",
    "Module",
    "Action Performed",
    "Expected Result",
    "Actual Result",
    "Status",
    "Failure Reason",
    "Execution Time (s)",
    "Screenshot Path",
    "Timestamp",
]
_COL_WIDTHS = [28, 22, 40, 40, 40, 10, 50, 18, 55, 22]

_FILL_PASS   = "C6EFCE"
_FILL_FAIL   = "FFC7CE"
_FILL_HEADER = "1F4E79"
_FONT_PASS   = "006100"
_FONT_FAIL   = "9C0006"
_STATUS_COL  = 6   # 1-based column index of the Status column


class ReportManager:
    """Session-scoped report manager; creates one Excel file per run."""

    def __init__(self, reports_dir: Path) -> None:
        self._path = self._make_path(reports_dir)
        self._wb   = None
        self._ws   = None
        self._row  = 2
        if _HAS_OPENPYXL:
            self._init_workbook()
            log.info("[Report] Created -> %s", self._path)
        else:
            log.warning("[Report] openpyxl not available – Excel reporting disabled")

    # ── Public ────────────────────────────────────────────────────────────────

    @property
    def filepath(self) -> Path:
        return self._path

    def write(
        self,
        tc_id: str,
        module: str,
        test_name: str,
        status: str,
        failure_reason: str = "",
        exec_time: float = 0.0,
        screenshot_path: str = "",
        action: str = "",
        expected: str = "",
        actual: str = "",
    ) -> None:
        """Write one result row.

        Positional args match the original signature so existing callers
        (that pass action/expected/actual as keyword-only or not at all)
        continue to work unchanged.
        """
        if not _HAS_OPENPYXL or self._ws is None:
            return
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        values = [
            tc_id,           # 1 Test Case Name
            module,          # 2 Module
            action,          # 3 Action Performed
            expected,        # 4 Expected Result
            actual,          # 5 Actual Result
            status,          # 6 Status  ← colored
            failure_reason,  # 7 Failure Reason
            f"{exec_time:.2f}",  # 8 Execution Time
            screenshot_path, # 9 Screenshot Path
            ts,              # 10 Timestamp
        ]
        for col, val in enumerate(values, start=1):
            cell = self._ws.cell(row=self._row, column=col, value=val)
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            if col == _STATUS_COL:
                if status.upper() == "PASS":
                    cell.fill = PatternFill("solid", fgColor=_FILL_PASS)
                    cell.font = Font(bold=True, color=_FONT_PASS)
                else:
                    cell.fill = PatternFill("solid", fgColor=_FILL_FAIL)
                    cell.font = Font(bold=True, color=_FONT_FAIL)
        self._row += 1
        self._safe_save()

    def save(self) -> None:
        self._safe_save()

    # ── Private ───────────────────────────────────────────────────────────────

    @staticmethod
    def _make_path(reports_dir: Path) -> Path:
        reports_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y-%m-%d_%I-%M-%p")
        return reports_dir / f"Event_Test_Report_{ts}.xlsx"

    def _init_workbook(self) -> None:
        self._wb = openpyxl.Workbook()
        self._ws = self._wb.active
        self._ws.title = "TestResults"
        self._ws.freeze_panes = "A2"

        header_fill = PatternFill("solid", fgColor=_FILL_HEADER)
        header_font = Font(bold=True, color="FFFFFF", size=11)

        for col, (header, width) in enumerate(zip(_HEADERS, _COL_WIDTHS), start=1):
            cell = self._ws.cell(row=1, column=col, value=header)
            cell.fill   = header_fill
            cell.font   = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
            self._ws.column_dimensions[
                openpyxl.utils.get_column_letter(col)
            ].width = width

        self._ws.row_dimensions[1].height = 22
        self._safe_save()

    def _safe_save(self) -> None:
        if self._wb is None:
            return
        try:
            self._wb.save(str(self._path))
        except Exception as exc:
            log.warning("[Report] Save failed: %s", exc)
