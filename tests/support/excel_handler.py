"""Excel utility for reading and writing test data and results.

Supports:
- Reading test cases from Excel sheets
- Writing test results (PASS/FAIL status with symbols and error messages)
- Formatting results with timestamps
"""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

try:
    import openpyxl
    from openpyxl.styles import PatternFill, Font, Alignment
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


class ExcelTestDataHandler:
    """Handle reading and writing test data/results from/to Excel files."""

    def __init__(self, filepath: str):
        """Initialize the Excel handler.
        
        Args:
            filepath: Path to the Excel file.
        
        Raises:
            RuntimeError: If openpyxl is not installed or file doesn't exist.
        """
        if not OPENPYXL_AVAILABLE:
            raise RuntimeError(
                "openpyxl is required for Excel functionality. "
                "Install it with: pip install openpyxl"
            )
        
        self.filepath = Path(filepath)
        if not self.filepath.exists():
            raise RuntimeError(f"Excel file not found: {filepath}")
        
        self.workbook = None
        self.worksheet = None

    def read_test_cases(self, sheet_name: str = "TestCases") -> List[Dict[str, Any]]:
        """Read test cases from an Excel sheet.
        
        Expects the first row to be headers and subsequent rows to be test data.
        
        Args:
            sheet_name: Name of the sheet containing test cases.
        
        Returns:
            List of dictionaries where each dict represents a test case.
        
        Example:
            [
                {
                    'EventName': 'Tech Summit 2024',
                    'StartDate': '2024-05-20',
                    'EndDate': '2024-05-22',
                    'Level': 'National',
                    'Mode': 'Hybrid',
                    'Type': 'Conference'
                },
                ...
            ]
        """
        try:
            wb = openpyxl.load_workbook(self.filepath)
            ws = wb[sheet_name]
            
            # Get headers from first row
            headers = []
            for cell in ws[1]:
                if cell.value:
                    headers.append(cell.value)
            
            if not headers:
                raise RuntimeError(f"No headers found in sheet '{sheet_name}'")
            
            # Read data rows
            test_cases = []
            for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=False), start=2):
                row_data = {}
                has_data = False
                
                for col_idx, cell in enumerate(row):
                    if col_idx < len(headers):
                        value = cell.value
                        if value is not None:
                            row_data[headers[col_idx]] = value
                            has_data = True
                
                if has_data:
                    row_data['_row_number'] = row_idx
                    test_cases.append(row_data)
            
            wb.close()
            return test_cases
        except KeyError as exc:
            raise RuntimeError(
                f"Sheet '{sheet_name}' not found in workbook. "
                f"Available sheets: {wb.sheetnames}"
            ) from exc
        except Exception as exc:
            raise RuntimeError(f"Failed to read test cases from Excel: {exc}") from exc

    def write_result(
        self,
        sheet_name: str,
        row_number: int,
        status: str,
        error_message: Optional[str] = None,
        result_column: str = "Result",
        error_column: str = "ErrorMessage",
        timestamp_column: Optional[str] = "Timestamp",
    ) -> None:
        """Write test result to Excel file.
        
        Args:
            sheet_name: Name of the sheet to write to.
            row_number: Row number to write to (1-indexed).
            status: Test status - 'PASS' or 'FAIL'.
            error_message: Optional error message for failed tests.
            result_column: Column letter or name for result.
            error_column: Column letter or name for error message.
            timestamp_column: Column letter or name for timestamp (optional).
        
        Raises:
            RuntimeError: If the sheet doesn't exist or write fails.
        """
        try:
            wb = openpyxl.load_workbook(self.filepath)
            ws = wb[sheet_name]
            
            # Convert column names to column indices
            result_col_idx = self._get_column_index(ws, result_column)
            error_col_idx = self._get_column_index(ws, error_column) if error_message else None
            timestamp_col_idx = self._get_column_index(ws, timestamp_column) if timestamp_column else None
            
            # Write result with symbol
            result_symbol = "✓" if status.upper() == "PASS" else "✗"
            result_text = f"{result_symbol} {status.upper()}"
            
            result_cell = ws.cell(row=row_number, column=result_col_idx)
            result_cell.value = result_text
            self._format_result_cell(result_cell, status.upper())
            
            # Write error message if provided
            if error_message and error_col_idx:
                error_cell = ws.cell(row=row_number, column=error_col_idx)
                error_cell.value = str(error_message)
                error_cell.alignment = Alignment(wrap_text=True)
            
            # Write timestamp if column specified
            if timestamp_col_idx:
                timestamp_cell = ws.cell(row=row_number, column=timestamp_col_idx)
                timestamp_cell.value = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            wb.save(self.filepath)
            wb.close()
        except KeyError as exc:
            raise RuntimeError(
                f"Sheet '{sheet_name}' not found in workbook"
            ) from exc
        except Exception as exc:
            raise RuntimeError(f"Failed to write result to Excel: {exc}") from exc

    def write_batch_results(
        self,
        sheet_name: str,
        results: List[Dict[str, Any]],
        result_column: str = "Result",
        error_column: str = "ErrorMessage",
        timestamp_column: Optional[str] = "Timestamp",
    ) -> None:
        """Write multiple test results to Excel file at once.
        
        Args:
            sheet_name: Name of the sheet to write to.
            results: List of result dictionaries, each containing:
                - 'row_number': Row index (1-indexed)
                - 'status': 'PASS' or 'FAIL'
                - 'error_message': Optional error message
            result_column: Column letter or name for result.
            error_column: Column letter or name for error message.
            timestamp_column: Column letter or name for timestamp (optional).
        """
        try:
            wb = openpyxl.load_workbook(self.filepath)
            ws = wb[sheet_name]
            
            # Convert column names to indices once
            result_col_idx = self._get_column_index(ws, result_column)
            error_col_idx = self._get_column_index(ws, error_column)
            timestamp_col_idx = self._get_column_index(ws, timestamp_column) if timestamp_column else None
            
            # Write all results
            for result in results:
                row_number = result.get('row_number')
                status = result.get('status', 'FAIL')
                error_message = result.get('error_message')
                
                if not row_number:
                    continue
                
                # Write result
                result_symbol = "✓" if status.upper() == "PASS" else "✗"
                result_text = f"{result_symbol} {status.upper()}"
                
                result_cell = ws.cell(row=row_number, column=result_col_idx)
                result_cell.value = result_text
                self._format_result_cell(result_cell, status.upper())
                
                # Write error message
                if error_message:
                    error_cell = ws.cell(row=row_number, column=error_col_idx)
                    error_cell.value = str(error_message)
                    error_cell.alignment = Alignment(wrap_text=True)
                
                # Write timestamp
                if timestamp_col_idx:
                    timestamp_cell = ws.cell(row=row_number, column=timestamp_col_idx)
                    timestamp_cell.value = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            wb.save(self.filepath)
            wb.close()
        except Exception as exc:
            raise RuntimeError(f"Failed to write batch results to Excel: {exc}") from exc

    @staticmethod
    def _get_column_index(ws, column_ref: str) -> int:
        """Get column index from column name or letter.
        
        Args:
            ws: Worksheet object.
            column_ref: Column name (from header) or letter (e.g., 'A', 'B', 'Result').
        
        Returns:
            Column index (1-indexed).
        """
        # Check if it's already a valid column letter
        if column_ref.isalpha() and len(column_ref) <= 3:
            try:
                return openpyxl.utils.get_column_number(column_ref)
            except Exception:
                pass
        
        # Search for column by header name
        for col_idx, cell in enumerate(ws[1], start=1):
            if cell.value and cell.value.strip().lower() == column_ref.lower():
                return col_idx
        
        # If not found, raise error
        raise ValueError(
            f"Column '{column_ref}' not found. Please check the column name or letter."
        )

    @staticmethod
    def _format_result_cell(cell, status: str) -> None:
        """Format result cell with color and font styling.
        
        Args:
            cell: The cell to format.
            status: 'PASS' or 'FAIL'.
        """
        if status == "PASS":
            # Green background for PASS
            cell.fill = PatternFill(start_color="00B050", end_color="00B050", fill_type="solid")
            cell.font = Font(color="FFFFFF", bold=True)
        else:
            # Red background for FAIL
            cell.fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")
            cell.font = Font(color="FFFFFF", bold=True)
        
        cell.alignment = Alignment(horizontal="center", vertical="center")

    def create_result_columns(
        self,
        sheet_name: str,
        result_column: str = "Result",
        error_column: str = "ErrorMessage",
        timestamp_column: Optional[str] = "Timestamp",
    ) -> None:
        """Create result columns in the Excel sheet if they don't exist.
        
        Args:
            sheet_name: Name of the sheet.
            result_column: Name of the result column.
            error_column: Name of the error message column.
            timestamp_column: Name of the timestamp column (optional).
        """
        try:
            wb = openpyxl.load_workbook(self.filepath)
            ws = wb[sheet_name]
            
            # Find the next available column
            max_col = ws.max_column + 1
            
            # Add headers if not already present
            headers_to_add = [
                (result_column, max_col),
                (error_column, max_col + 1),
            ]
            if timestamp_column:
                headers_to_add.append((timestamp_column, max_col + 2))
            
            for header_name, col_idx in headers_to_add:
                if not any(cell.value == header_name for cell in ws[1]):
                    ws.cell(row=1, column=col_idx).value = header_name
            
            wb.save(self.filepath)
            wb.close()
        except Exception as exc:
            raise RuntimeError(f"Failed to create result columns: {exc}") from exc
