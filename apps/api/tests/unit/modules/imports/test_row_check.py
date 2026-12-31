from datetime import UTC, datetime, timedelta

import pytest

from modules.consent.constants.consent_sources import ConsentSource
from modules.imports.utils import row_check_util
from modules.imports.utils.file_reader_util import FileProblem
from modules.imports.utils.row_check_util import check_rows
from shared.utils.time_util import INDIA

GOOD = {
    "name": "Asha",
    "phone": "98765 43210",
    "consent": "yes",
    "consent source": "billing form",
    "consent date": "31/01/2026",
    "tags": "",
}


def check(*changes):
    return check_rows([(number, {**GOOD, **change}) for number, change in enumerate(changes, start=2)])


def only(result):
    assert not result.rejections, result.rejections
    return next(iter(result.people.values()))


def test_a_good_row():
    person = only(check({"tags": "VIP; Pune,vip"}))
    assert (person.phone, person.name) == ("919876543210", "Asha")
    assert list(person.tags) == ["vip", "pune"]
    assert person.consent.source is ConsentSource.BILLING_FORM
    assert person.consent.given_at == datetime(2026, 1, 31, tzinfo=INDIA)


@pytest.mark.parametrize("answer", ["", "No", "n", "FALSE", "0"])
def test_without_a_yes_there_is_no_consent(answer):
    assert only(check({"consent": answer})).consent is None


@pytest.mark.parametrize("answer", ["YES", "y", "True", "1"])
def test_ways_to_write_yes(answer):
    assert only(check({"consent": answer})).consent


@pytest.mark.parametrize(
    "text",
    [
        "31/01/2026",
        "31-1-2026",
        "31.01.2026",
        "2026-01-31",
        "31-Jan-26",
        "31 January 2026",
        datetime(2026, 1, 31),
    ],
)
def test_ways_to_write_a_date(text):
    assert only(check({"consent date": text})).consent.given_at == datetime(2026, 1, 31, tzinfo=INDIA)


def test_the_day_comes_first_and_today_is_fine():
    assert only(check({"consent date": "02/03/2026"})).consent.given_at.month == 3
    today = datetime.now(INDIA).strftime("%d/%m/%Y")
    assert only(check({"consent date": today})).consent


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"phone": ""}, "missing"),
        ({"phone": "98765"}, "10 digits"),
        ({"phone": "9.87654E+09"}, "Excel shortened"),
        ({"name": "x" * 101}, "name"),
        ({"name": "a\x00"}, "name"),
        ({"tags": "x" * 51}, "tags"),
        ({"tags": ";".join(map(str, range(21)))}, "tags"),
        ({"consent": "maybe"}, "yes or no"),
        ({"consent source": ""}, "source and a date"),
        ({"consent date": ""}, "source and a date"),
        ({"consent source": "friend"}, "billing form, signed form"),
        ({"consent source": "other"}, "must be one of"),
        ({"consent source": "whatsapp reply"}, "must be one of"),
        ({"consent date": "12/31/2026"}, "DD/MM/YYYY"),
        ({"consent date": "31/01/26"}, "DD/MM/YYYY"),
        ({"consent date": "46000"}, "DD/MM/YYYY"),
        ({"consent date": "31/12/1999"}, "before 2000"),
        ({"consent date": datetime.now(UTC) + timedelta(days=2)}, "future"),
    ],
)
def test_bad_rows_have_a_reason_and_do_not_stop_the_others(change, reason):
    result = check(change, {"phone": "9123456780"})
    assert list(result.people) == ["919123456780"]
    assert [row.row_number for row in result.rejections] == [2]
    assert reason in result.rejections[0].reason
    assert "\x00" not in result.rejections[0].raw_name


def test_rows_with_one_number_become_one_person():
    person = only(
        check(
            {"name": "", "tags": "a", "consent date": "01/01/2026"},
            {"name": "Asha", "tags": "b", "consent date": "03/01/2026", "consent source": "website"},
            {"name": "Other", "phone": "+91 9876543210", "consent": "no"},
            {"consent date": "02/01/2026"},
        )
    )
    assert (person.name, set(person.tags)) == ("Asha", {"a", "b"})
    assert (person.consent.source, person.consent.row_number) == (ConsentSource.WEBSITE, 3)


def test_files_that_are_too_big_are_refused(monkeypatch):
    monkeypatch.setattr(row_check_util, "MAX_ROWS", 2)
    assert check({}, {}).good_rows == 2
    with pytest.raises(FileProblem, match="at most 2 rows"):
        check({}, {}, {})


def test_too_many_different_tags_are_refused(monkeypatch):
    monkeypatch.setattr(row_check_util, "MAX_DIFFERENT_TAGS", 2)
    with pytest.raises(FileProblem, match="different tags"):
        check({"tags": "a;b"}, {"tags": "c"})
