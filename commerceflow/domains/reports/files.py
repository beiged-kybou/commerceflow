"""Writes reports as downloadable CSV and Excel files."""

import csv
import io
from collections.abc import Sequence
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.worksheet.worksheet import Worksheet
from pydantic import BaseModel

from commerceflow.domains.reports.schemas import Summary

# A cell starting with one of these can run as a formula when opened in Excel.
FORMULA_PREFIXES = ("=", "+", "-", "@")


def _safe_cell(value: Any) -> Any:
    """Neutralise text that a spreadsheet would treat as a formula."""
    is_formula = isinstance(value, str) and value.startswith(FORMULA_PREFIXES)
    return f"'{value}" if is_formula else value


def to_csv(rows: Sequence[dict[str, Any]], columns: Sequence[str]) -> str:
    """Write rows as CSV text with the given columns."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows({name: _safe_cell(row[name]) for name in columns} for row in rows)
    return buffer.getvalue()


def _fill_sheet(sheet: Worksheet, title: str, records: Sequence[BaseModel]) -> None:
    """Write records as a table with a bold heading row."""
    sheet.title = title
    if not records:
        return
    sheet.append([name.replace("_", " ").capitalize() for name in type(records[0]).model_fields])
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for record in records:
        sheet.append([_safe_cell(value) for value in record.model_dump().values()])


def summary_workbook(summary: Summary) -> bytes:
    """Return the management summary as an Excel workbook."""
    workbook = Workbook()
    workbook.remove(workbook.worksheets[0])
    for title, records in (
        ("Totals", [summary.totals]),
        ("Cash and delivery", [summary.cash_and_delivery]),
        ("Daily sales", summary.daily),
        ("Channels", summary.channels),
        ("Open work", [summary.open_work]),
        ("About this report", [summary.filter]),
    ):
        _fill_sheet(workbook.create_sheet(), title, records)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
