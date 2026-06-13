"""Excel utility: read test cases and write results row-by-row."""
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    _AVAILABLE = True
except ImportError:
    _AVAILABLE = False

from utils.logger import get_logger

log = get_logger(__name__)

_PASS_FILL = PatternFill(start_color="00B050", end_color="00B050", fill_type="solid") if _AVAILABLE else None
_FAIL_FILL = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid") if _AVAILABLE else None
_WHITE_FONT = Font(color="FFFFFF", bold=True) if _AVAILABLE else None
_CENTER     = Alignment(horizontal="center", vertical="center", wrap_text=True) if _AVAILABLE else None
_WRAP       = Alignment(wrap_text=True, vertical="top") if _AVAILABLE else None


class ExcelHandler:
    """Read test cases and write PASS/FAIL results to an Excel workbook."""

    def __init__(self, filepath: str | Path):
        if not _AVAILABLE:
            raise RuntimeError("openpyxl is required: pip install openpyxl")
        self.filepath = Path(filepath)
        if not self.filepath.exists():
            raise FileNotFoundError(f"Excel file not found: {filepath}")

    # ── Read ────────────────────────────────────────────────────────────────

    def read_test_cases(self, sheet_name: str = "TestCases") -> List[Dict[str, Any]]:
        """Return a list of dicts from the named sheet (row 1 = headers)."""
        wb = openpyxl.load_workbook(self.filepath)
        if sheet_name not in wb.sheetnames:
            raise RuntimeError(f"Sheet '{sheet_name}' not found in {self.filepath.name}")
        ws = wb[sheet_name]
        headers = [cell.value for cell in ws[1] if cell.value]
        rows = []
        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            data = {headers[i]: row[i] for i in range(len(headers)) if i < len(row)}
            if any(v is not None for v in data.values()):
                data["_row"] = row_idx
                rows.append(data)
        wb.close()
        return rows

    # ── Write ───────────────────────────────────────────────────────────────

    def write_result(
        self,
        sheet_name: str,
        row_number: int,
        status: str,
        error_message: str = "",
        actual_result: str = "",
        result_col: str = "Result",
        error_col: str = "ErrorMessage",
        actual_col: str = "ActualResult",
        ts_col: str = "Timestamp",
    ) -> None:
        """Write PASS/FAIL + metadata to a single row in the Results sheet."""
        try:
            wb = openpyxl.load_workbook(self.filepath)
            if sheet_name not in wb.sheetnames:
                log.warning("Sheet '%s' not found – skipping result write", sheet_name)
                wb.close()
                return
            ws = wb[sheet_name]
            col_map = {cell.value: idx for idx, cell in enumerate(ws[1], start=1) if cell.value}

            def _write(col_name, value, fmt=None):
                idx = col_map.get(col_name)
                if idx:
                    cell = ws.cell(row=row_number, column=idx)
                    cell.value = value
                    if fmt:
                        cell.fill   = _PASS_FILL if status.upper() == "PASS" else _FAIL_FILL
                        cell.font   = _WHITE_FONT
                        cell.alignment = _CENTER
                    else:
                        cell.alignment = _WRAP

            _write(result_col, status.upper(), fmt=True)
            _write(error_col,  error_message or "")
            _write(actual_col, actual_result or "")
            _write(ts_col, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

            wb.save(self.filepath)
            wb.close()
            log.debug("Result written: row=%s status=%s", row_number, status.upper())
        except Exception as exc:
            log.error("Failed to write result (row=%s): %s", row_number, exc)

    def write_result_by_id(
        self,
        tc_id: str,
        status: str,
        error_message: str = "",
        actual_result: str = "",
        sheet_name: str = "Results",
        id_col: str = "TC_ID",
    ) -> None:
        """Find the row by TC_ID and write the result."""
        try:
            wb = openpyxl.load_workbook(self.filepath)
            if sheet_name not in wb.sheetnames:
                wb.close()
                return
            ws = wb[sheet_name]
            col_map = {cell.value: idx for idx, cell in enumerate(ws[1], start=1) if cell.value}
            id_idx = col_map.get(id_col)
            if not id_idx:
                wb.close()
                return
            for row in ws.iter_rows(min_row=2):
                if row[id_idx - 1].value == tc_id:
                    row_num = row[0].row
                    wb.close()
                    return self.write_result(sheet_name, row_num, status, error_message, actual_result)
            wb.close()
        except Exception as exc:
            log.error("Failed write_result_by_id %s: %s", tc_id, exc)
