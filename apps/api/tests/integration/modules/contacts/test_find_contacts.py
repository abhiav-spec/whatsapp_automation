"""List, open and export."""

import csv
import io

import pytest


@pytest.fixture
def people(db, add_contact, add_tag):
    vip, regular = add_tag("vip"), add_tag("Regular")
    add_contact(name="Asha", phone="9876543210", tag_ids=[vip, regular])
    add_contact(name="Bala 100%", phone="9123456780", tag_ids=[regular])
    chitra = add_contact(phone="9000000099")
    db.rows(
        "insert into consent_events (contact_id, action, source, proof_note)"
        " values (%s, 'granted', 'form', 'A 1')",
        chitra["id"],
    )
    return {"vip": vip, "chitra": chitra["id"]}


def phones(answer):
    assert answer.status_code == 200, answer.text
    return [item["phone"][-4:] for item in answer.json()["items"]]


def test_newest_first_with_tags(staff, people):
    answer = staff.get("/contacts")
    assert phones(answer) == ["0099", "6780", "3210"]
    assert [tag["name"] for tag in answer.json()["items"][2]["tags"]] == ["Regular", "vip"]
    assert answer.json()["items"][0]["tags"] == []


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ({"search": "asha"}, ["3210"]),
        ({"search": "98765"}, ["3210"]),
        ({"search": "098765 43210"}, ["3210"]),
        ({"search": "+91 98765-43210"}, ["3210"]),
        ({"search": "%"}, ["6780"]),
        ({"search": "0"}, ["6780"]),  # only in the name "100%"; a lone 0 is not a number
        ({"search": "100"}, ["6780"]),
        ({"search": "nobody"}, []),
        ({"consent_status": "granted"}, ["0099"]),
        ({"consent_status": "none"}, ["6780", "3210"]),
        ({"page_size": 2}, ["0099", "6780"]),
        ({"page_size": 2, "page": 2}, ["3210"]),
    ],
)
def test_filters_and_pages(staff, people, query, expected):
    assert phones(staff.get("/contacts", params=query)) == expected


def test_filter_by_tag(staff, people):
    answer = staff.get("/contacts", params={"tag_id": people["vip"]})
    assert phones(answer) == ["3210"]
    assert answer.json()["total"] == 1


@pytest.mark.parametrize(
    "query", [{"tag_id": "vip"}, {"consent_status": "yes"}, {"search": "a\x00"}, {"phone": "9876543210"}]
)
def test_wrong_filters_are_refused(staff, query):
    assert staff.get("/contacts", params=query).status_code == 422


def test_one_customer_shows_the_consent_history(db, staff, people):
    db.rows(
        "insert into consent_events (contact_id, action, source, user_id)"
        " values (%s, 'opted_out', 'call', %s)",
        people["chitra"],
        staff.user.id,
    )
    others = "select id, 'granted', 'website' from contacts where name = 'Asha'"
    db.rows("insert into consent_events (contact_id, action, source) " + others)
    body = staff.get(f"/contacts/{people['chitra']}").json()
    assert body["consent_status"] == "opted_out"
    history = [(e["action"], e["source"], e["proof_note"], e["recorded_by"]) for e in body["consent_history"]]
    assert history == [("opted_out", "call", None, "Test User"), ("granted", "form", "A 1", None)]


def test_export_uses_the_filters_and_is_recorded(db, admin, people):
    db.rows("update contacts set name = '=1+1' where name = 'Asha'")
    answer = admin.get("/contacts/export", params={"search": "9"})
    assert answer.headers["content-type"].startswith("text/csv")
    assert answer.headers["content-disposition"].startswith('attachment; filename="contacts-20')
    assert answer.headers["cache-control"] == "no-store"
    rows = list(csv.DictReader(io.StringIO(answer.content.decode("utf-8-sig"))))
    assert [row["phone"] for row in rows] == ["919000000099", "919123456780", "919876543210"]
    assert (rows[2]["name"], rows[2]["tags"]) == ("'=1+1", "Regular; vip")
    assert rows[0]["consent"] == "granted" and rows[0]["consent date"]
    only_vip = admin.get("/contacts/export", params={"tag_id": people["vip"]}).text
    assert len(only_vip.splitlines()) == 2
    query = "select user_id, details from audit_logs where action = 'contact.exported' order by id"
    assert db.rows(query) == [(admin.user.id, {"count": 3}), (admin.user.id, {"count": 1})]
