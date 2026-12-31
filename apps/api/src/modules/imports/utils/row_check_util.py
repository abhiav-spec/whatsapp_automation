"""Check each row, and join rows with the same number."""

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime

from modules.consent.constants.consent_sources import ConsentSource
from modules.imports.constants.import_constants import MAX_DIFFERENT_TAGS, MAX_ROWS
from modules.imports.utils.file_reader_util import Cell, FileProblem, Row
from shared.utils.phone_util import clean_phone
from shared.utils.time_util import INDIA

YES = {"yes", "y", "true", "1"}
NO = {"", "no", "n", "false", "0"}
SOURCES = {source.value: source for source in ConsentSource if source is not ConsentSource.OTHER}
# Day first, as in India. A two-digit year only with the name of the month, so that it is clear.
DATE_FORMATS = ("%d-%m-%Y", "%Y-%m-%d", "%d-%b-%Y", "%d-%B-%Y", "%d-%b-%y")
CONTROL = re.compile(r"[\x00-\x1f\x7f]")


class RowProblem(Exception):
    """The reason is shown to the user."""


@dataclass(frozen=True)
class Consent:
    source: ConsentSource
    given_at: datetime
    row_number: int


@dataclass
class Person:
    phone: str
    name: str | None = None
    tags: dict[str, str] = field(default_factory=dict)  # small letters -> as written
    consent: Consent | None = None


@dataclass(frozen=True)
class Rejection:
    row_number: int
    raw_name: str
    raw_phone: str
    reason: str


@dataclass
class CheckedFile:
    people: dict[str, Person] = field(default_factory=dict)
    rejections: list[Rejection] = field(default_factory=list)
    good_rows: int = 0


def _phone(cell: Cell) -> str:
    text = str(cell)
    if not text:
        raise RowProblem("The phone number is missing")
    if re.fullmatch(r"[0-9.]+E\+?[0-9]+", text, re.IGNORECASE):
        raise RowProblem("Excel shortened this number. Format the column as text and enter it again")
    phone = clean_phone(text)
    if phone is None:
        raise RowProblem("This is not an Indian mobile number with 10 digits")
    return phone


def _name(cell: Cell) -> str | None:
    name = str(cell)
    if len(name) > 100 or CONTROL.search(name):
        raise RowProblem("The name is too long or has characters that cannot be used")
    return name or None


def _tags(cell: Cell) -> dict[str, str]:
    tags = [tag.strip() for tag in re.split(r"[;,]", str(cell)) if tag.strip()]
    if any(len(tag) > 50 or CONTROL.search(tag) for tag in tags) or len(tags) > 20:
        raise RowProblem("Use at most 20 tags with up to 50 characters each")
    return {tag.lower(): tag for tag in tags}


def _date(cell: Cell) -> datetime:
    if isinstance(cell, datetime):
        moment = cell.replace(tzinfo=INDIA)
    else:
        text = re.sub(r"[/. ]", "-", cell)
        for pattern in DATE_FORMATS:
            try:
                moment = datetime.strptime(text, pattern).replace(tzinfo=INDIA)
                break
            except ValueError:
                continue
        else:
            raise RowProblem("Write the consent date as DD/MM/YYYY")
    if moment > datetime.now(UTC) or moment.year < 2000:
        raise RowProblem("The consent date is in the future or before 2000")
    return moment


def _consent(row: dict[str, Cell], number: int) -> Consent | None:
    answer = str(row["consent"]).lower()
    if answer in NO:
        return None
    if answer not in YES:
        raise RowProblem("Write yes or no in the consent column")
    if not row["consent source"] or not row["consent date"]:
        raise RowProblem("Consent needs a source and a date")
    source = SOURCES.get(re.sub(r"[\s-]+", "_", str(row["consent source"]).lower()))
    if source is None:
        raise RowProblem(f"The consent source must be one of: {', '.join(SOURCES).replace('_', ' ')}")
    return Consent(source, _date(row["consent date"]), number)


def _join(person: Person, name: str | None, tags: dict[str, str], consent: Consent | None) -> None:
    """The first name wins, all tags are kept, and the newest consent counts."""
    person.name = person.name or name
    person.tags = {**tags, **person.tags}
    if consent and (person.consent is None or consent.given_at > person.consent.given_at):
        person.consent = consent


def check_rows(rows: Iterable[Row]) -> CheckedFile:
    result = CheckedFile()
    all_tags: set[str] = set()
    for count, (number, row) in enumerate(rows, start=1):
        if count > MAX_ROWS:
            raise FileProblem(f"A file can have at most {MAX_ROWS:,} rows. Split it into smaller files.")
        try:
            phone, name, tags = _phone(row["phone"]), _name(row["name"]), _tags(row.get("tags", ""))
            consent = _consent(row, number)
        except RowProblem as problem:
            raw = [CONTROL.sub("", str(row[column]))[:200] for column in ("name", "phone")]
            result.rejections.append(Rejection(number, *raw, str(problem)))
            continue
        all_tags |= tags.keys()
        if len(all_tags) > MAX_DIFFERENT_TAGS:
            raise FileProblem(
                f"This file has more than {MAX_DIFFERENT_TAGS} different tags. Check that column."
            )
        result.good_rows += 1
        _join(result.people.setdefault(phone, Person(phone)), name, tags, consent)
    return result
