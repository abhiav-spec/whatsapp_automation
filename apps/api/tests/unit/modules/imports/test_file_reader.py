import io
import zipfile
from datetime import date, datetime

import pytest
from openpyxl import Workbook

from modules.imports.constants import import_constants
from modules.imports.utils import file_reader_util
from modules.imports.utils.file_reader_util import FileProblem, check_file, read_rows

HEADER = "name,phone,consent,consent source,consent date"


def csv_rows(text: str, encoding="utf-8"):
    return list(read_rows(text.encode(encoding), "a.csv"))


def xlsx(*rows) -> bytes:
    book = Workbook()
    for row in rows:
        book.active.append(row)
    file = io.BytesIO()
    book.save(file)
    return file.getvalue()


def test_columns_may_be_in_any_order_with_others_between():
    text = (
        "City,Consent_Date,PHONE , consent-source,Consent,Name,Tags\nPune,1/1/2026,98765,website,yes,Asha,VIP"
    )
    assert csv_rows(text) == [
        (
            2,
            {
                "name": "Asha",
                "phone": "98765",
                "consent": "yes",
                "consent source": "website",
                "consent date": "1/1/2026",
                "tags": "VIP",
            },
        )
    ]


def test_empty_rows_are_skipped_and_row_numbers_stay_right():
    rows = csv_rows(f"\n{HEADER}\n\n,,,,\nAsha,1\n")
    assert [(number, row["name"], row["consent"]) for number, row in rows] == [(5, "Asha", "")]


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16"])
@pytest.mark.parametrize("delimiter", [",", ";", "\t"])
def test_csv_files_from_different_programs(encoding, delimiter):
    text = f"{HEADER}\r\nआशा,1,,,\r\n".replace(",", delimiter)
    assert csv_rows(text, encoding)[0][1]["name"] == "आशा"


def test_excel_numbers_and_dates_are_read_as_people_see_them():
    data = xlsx(
        HEADER.split(","),
        ["Asha", 9876543210, True, "website", datetime(2026, 1, 31)],
        [None, 9876543210.0, None, None, date(2026, 1, 31)],
        ["  Bala \n K ", "98765 43210", "yes", "", "31/01/2026"],
    )
    rows = [row for _, row in read_rows(data, "A.XLSX")]
    assert [row["phone"] for row in rows] == ["9876543210", "9876543210", "98765 43210"]
    assert rows[0]["consent"] == "True"
    assert rows[0]["consent date"] == rows[1]["consent date"] == datetime(2026, 1, 31)
    assert (rows[1]["name"], rows[2]["name"]) == ("", "Bala K")


@pytest.mark.parametrize(
    ("data", "name", "reason"),
    [
        (b"", "a.csv", "empty"),
        (HEADER.encode(), "a.csv", "no customers"),
        (b"name,phone\nAsha,1", "a.csv", "consent, consent source, consent date"),
        ((HEADER + ",Phone\na,1,,,,2").encode(), "a.csv", "twice: phone"),
        (b"x", "a.pdf", ".xlsx or .csv"),
        (b"x", "customers", ".xlsx or .csv"),
        (b"PK\x03\x04", "a.csv", "cannot be read"),
        (b"hello", "a.xlsx", "cannot be read"),
        (b"PK\x03\x04 broken", "a.xlsx", "cannot be read"),
        (b"\xd0\xcf\x11\xe0", "a.xlsx", "password"),
        (HEADER.encode() + b"\nJos\xe9,1,,,", "a.csv", "CSV UTF-8"),
        ((HEADER + "\n" + "x" * 200_000).encode(), "a.csv", "cannot be read"),
    ],
)
def test_other_files_are_refused_with_a_reason(data, name, reason):
    with pytest.raises(FileProblem, match=reason):
        check_file(data, name)


def test_a_zip_that_is_not_excel_is_refused():
    file = io.BytesIO()
    with zipfile.ZipFile(file, "w") as archive:
        archive.writestr("a.txt", "hello")
    with pytest.raises(FileProblem, match="cannot be read"):
        check_file(file.getvalue(), "a.xlsx")


def test_a_small_file_that_unpacks_to_a_huge_one_is_refused(monkeypatch):
    assert import_constants.MAX_UNPACKED_BYTES <= 200 * 1024 * 1024
    monkeypatch.setattr(file_reader_util, "MAX_UNPACKED_BYTES", 1000)
    with pytest.raises(FileProblem, match="when unpacked"):
        check_file(xlsx(HEADER.split(","), ["Asha", 1]), "a.xlsx")


BOMB = "".join(f'<!ENTITY a{i} "{f"&a{i - 1};" * 10}">' for i in range(1, 10))


@pytest.mark.parametrize(
    "entities",
    [
        '<!ENTITY a9 SYSTEM "file:///etc/hostname">',  # inserts a file of the server
        '<!ENTITY a0 "xxxxxxxxxx">' + BOMB,  # grows to 10 GB
    ],
)
def test_known_attacks_inside_an_excel_file_are_refused(entities):
    file = io.BytesIO()
    with (
        zipfile.ZipFile(io.BytesIO(xlsx(HEADER.split(","), ["Asha", "SECRET"]))) as old,
        zipfile.ZipFile(file, "w") as new,
    ):
        for part in old.namelist():
            text = old.read(part).decode()
            if part == "xl/worksheets/sheet1.xml":
                assert "SECRET" in text
                start = text.index("<worksheet")
                text = f"{text[:start]}<!DOCTYPE x [{entities}]>{text[start:].replace('SECRET', '&a9;')}"
            new.writestr(part, text)
    with pytest.raises(FileProblem, match="cannot be read"):
        check_file(file.getvalue(), "a.xlsx")
