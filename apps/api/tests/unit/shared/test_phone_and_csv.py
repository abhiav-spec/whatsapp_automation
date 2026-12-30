import csv
import io
import logging
from datetime import UTC, datetime

import pytest

from modules.contacts.utils.phone_hash_util import hash_phone
from shared.logger.logger import SafeFormatter
from shared.utils.csv_util import make_csv
from shared.utils.phone_util import clean_phone
from shared.utils.time_util import indian_time


@pytest.mark.parametrize(
    "text",
    [
        "9876543210",
        " 98765 43210 ",
        "98765-43210",
        "(98765) 43210",
        "09876543210",
        "919876543210",
        "+919876543210",
        "+91 98765-43210",
        "+91 (0) 98765 43210",
        "0091 98765 43210",
        "\u202a+91\u00a098765\u201143210\u202c",  # copied from a phone, with invisible characters
    ],
)
def test_every_usual_way_to_write_a_number_is_saved_the_same(text):
    assert clean_phone(text) == "919876543210"


@pytest.mark.parametrize(
    "text",
    [
        "",
        "abc",
        "12345",
        "5876543210",  # Indian mobile numbers start with 6 to 9
        "98765432101",
        "987654321",
        "+1 415 555 0100",
        "+98 765 432 10",  # Iran, not an Indian number without 91
        "0098 765 43210",
        "91 5876543210",
        "98765x43210",
        "९८७६५४३२१०",  # digits of another script
        "9876543210; drop table contacts",
        "98+76543210",
    ],
)
def test_other_numbers_are_refused(text):
    assert clean_phone(text) is None


def test_the_phone_hash_needs_the_key():
    assert hash_phone("919876543210", "a" * 50) == hash_phone("919876543210", "a" * 50)
    assert hash_phone("919876543210", "a" * 50) != hash_phone("919876543210", "b" * 50)
    assert hash_phone("919876543210", "a" * 50) != hash_phone("919876543211", "a" * 50)


@pytest.mark.parametrize("text", ["=1+1", "+1", "-1", "@SUM(A1)", " =1+1", "\t=1"])
def test_formulas_become_plain_text(text):
    row = list(csv.reader(io.StringIO(make_csv(["h"], [[text]]).decode("utf-8-sig"))))[1]
    assert row == ["'" + text]


def test_csv_keeps_commas_quotes_and_hindi():
    cells = ['Asha, "VIP"', "आशा", ""]
    rows = list(csv.reader(io.StringIO(make_csv(["a", "b", "c"], [cells]).decode("utf-8-sig"))))
    assert rows == [["a", "b", "c"], cells]


def test_times_are_shown_in_indian_time():
    assert indian_time(datetime(2026, 12, 30, 20, 0, tzinfo=UTC)) == "2026-12-31 01:30"
    assert indian_time(None) == ""


def test_searches_never_reach_the_logs():
    path = "/api/v1/contacts?search=Asha%20Rao&page=2"
    values = ("127.0.0.1:5000", "GET", path, "1.1", 200)
    record = logging.LogRecord("uvicorn.access", 20, "", 0, '%s - "%s %s HTTP/%s" %d', values, None)
    line = SafeFormatter().format(record)
    assert "/api/v1/contacts" in line and "200" in line
    assert "Asha" not in line


@pytest.mark.parametrize("phone", ["9876543210", "919876543210", "+91 98765 43210"])
def test_numbers_are_hidden_in_logs(phone):
    record = logging.LogRecord("x", 20, "", 0, f"sent to {phone}", None, None)
    line = SafeFormatter().format(record)
    assert line.endswith("sent to ******3210")
