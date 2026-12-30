"""Safe CSV files."""

import csv
import io
from collections.abc import Iterable, Sequence

RUNS_IN_EXCEL = ("=", "+", "-", "@", "\t", "\r", "\n")


def safe_cell(text: str) -> str:
    """Excel runs a cell that starts like a formula. A ' in front turns it into plain text."""
    return "'" + text if text.lstrip(" ").startswith(RUNS_IN_EXCEL) else text


def make_csv(header: Sequence[str], rows: Iterable[Sequence[str | None]]) -> bytes:
    file = io.StringIO()
    writer = csv.writer(file)
    writer.writerow(header)
    writer.writerows([safe_cell(cell or "") for cell in row] for row in rows)
    return file.getvalue().encode("utf-8-sig")  # the mark at the start makes Excel show Hindi correctly
