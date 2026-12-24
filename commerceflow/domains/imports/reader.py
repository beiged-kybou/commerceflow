"""Reads CSV and Excel uploads into plain rows of text."""

import csv
import io
from datetime import datetime
from typing import Any

from openpyxl import load_workbook

from commerceflow.core.errors import DomainError

Row = dict[str, str]


def _cell_text(value: Any) -> str:
    """Return a spreadsheet cell as text; dates become ISO 8601."""
    if value is None:
        return ""
    return value.isoformat() if isinstance(value, datetime) else str(value).strip()


def _read_csv(content: bytes) -> list[Row]:
    """Read UTF-8 CSV, with or without the marker Excel adds."""
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    return [{key: _cell_text(value) for key, value in row.items() if key} for row in reader]


def _read_xlsx(content: bytes) -> list[Row]:
    """Read the first sheet of a workbook, using its first row as headings."""
    sheet = load_workbook(io.BytesIO(content), read_only=True, data_only=True).worksheets[0]
    headings, *rows = [[_cell_text(cell) for cell in row] for row in sheet.values]
    return [dict(zip(headings, row, strict=False)) for row in rows if any(row)]


READERS = {"csv": _read_csv, "xlsx": _read_xlsx}


def read_rows(filename: str, content: bytes) -> list[Row]:
    """Read an upload with the reader that fits its file extension."""
    extension = filename.rsplit(".", 1)[-1].lower()
    if extension not in READERS:
        raise DomainError("unsupported_file", "Upload a .csv or .xlsx file.")
    try:
        rows = READERS[extension](content)
    except Exception as error:  # the parsers raise many unrelated error types
        raise DomainError("unreadable_file", "The file could not be read.") from error
    if not rows:
        raise DomainError("empty_file", "The file has no data rows.")
    return rows
