"""Read .xlsx and .csv safely. The file comes from outside, so nothing in it is trusted."""

import csv
import io
import re
import zipfile
from collections.abc import Iterator
from datetime import date, datetime

from openpyxl import load_workbook

from modules.imports.constants.import_constants import MAX_UNPACKED_BYTES, NEEDED_COLUMNS, TAGS_COLUMN
from shared.errors.app_errors import RuleBroken

type Cell = str | datetime
type Row = tuple[int, dict[str, Cell]]  # the row number in the file, and the cell of each known column


class FileProblem(RuleBroken):
    code = "wrong_file"


CANNOT_READ = "This file cannot be read. Open it in Excel, save it again as .xlsx, and try once more."


def _text(value: object) -> Cell:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day)
    if isinstance(value, float) and value.is_integer():
        value = int(value)  # Excel keeps 9876543210 as 9876543210.0
    return re.sub(r"\s+", " ", str(value)).strip()


def _xlsx_rows(data: bytes) -> Iterator[list[Cell]]:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if sum(part.file_size for part in archive.infolist()) > MAX_UNPACKED_BYTES:
                raise FileProblem("This file is too large when unpacked.")
        # read_only keeps memory low. data_only reads the result of a formula, not the formula.
        book = load_workbook(io.BytesIO(data), read_only=True, data_only=True, keep_links=False)
        try:
            sheet = book.worksheets[0]
            sheet.reset_dimensions()  # some programs write a wrong size, and rows would be missed
            for row in sheet.iter_rows(values_only=True):
                yield [_text(value) for value in row]
        finally:
            book.close()
    except FileProblem:
        raise
    except Exception:  # a broken file can fail in many ways
        raise FileProblem(CANNOT_READ) from None


def _csv_rows(data: bytes) -> Iterator[list[Cell]]:
    try:
        text = data.decode("utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    except UnicodeDecodeError:
        raise FileProblem('Save the file in Excel as "CSV UTF-8" or .xlsx, and try once more.') from None
    first_line = text.lstrip().split("\n", 1)[0]
    delimiter = max(",;\t", key=first_line.count)
    try:
        for row in csv.reader(io.StringIO(text, newline=""), delimiter=delimiter):
            yield [_text(value) for value in row]
    except csv.Error:
        raise FileProblem(CANNOT_READ) from None


def _all_rows(data: bytes, file_name: str) -> Iterator[list[Cell]]:
    kind = file_name.lower().rpartition(".")[2]
    if kind not in {"xlsx", "csv"}:
        raise FileProblem("Upload an .xlsx or .csv file.")
    if data.startswith(b"\xd0\xcf\x11\xe0"):
        raise FileProblem("This is an old Excel file or has a password. Save it as .xlsx without a password.")
    is_zip = data.startswith(b"PK")
    if is_zip != (kind == "xlsx"):
        raise FileProblem(CANNOT_READ)
    return _xlsx_rows(data) if is_zip else _csv_rows(data)


def _find_columns(header: list[Cell]) -> dict[str, int]:
    names = [re.sub(r"[\s_-]+", " ", str(cell)).strip().lower() for cell in header]
    missing = [name for name in NEEDED_COLUMNS if name not in names]
    if missing:
        raise FileProblem(f"These columns are missing in the first row: {', '.join(missing)}.")
    known = [name for name in (*NEEDED_COLUMNS, TAGS_COLUMN) if name in names]
    twice = [name for name in known if names.count(name) > 1]
    if twice:
        raise FileProblem(f"These columns are there twice: {', '.join(twice)}.")
    return {name: names.index(name) for name in known}


def read_rows(data: bytes, file_name: str) -> Iterator[Row]:
    """Check the header, then give each row that is not empty."""
    columns: dict[str, int] | None = None
    for number, cells in enumerate(_all_rows(data, file_name), start=1):
        if not any(cells):
            continue
        if columns is None:
            columns = _find_columns(cells)
            continue
        row = {name: cells[index] if index < len(cells) else "" for name, index in columns.items()}
        if any(row.values()):
            yield number, row
    if columns is None:
        raise FileProblem("This file is empty.")


def check_file(data: bytes, file_name: str) -> None:
    """Fail early: read the header and the first row."""
    if next(read_rows(data, file_name), None) is None:
        raise FileProblem("This file has no customers.")
