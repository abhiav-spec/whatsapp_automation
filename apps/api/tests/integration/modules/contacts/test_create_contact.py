from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from factories import error_code


def test_a_customer_is_saved_with_a_clean_number_and_no_consent(db, staff, add_tag):
    vip = add_tag("VIP")
    body = {"phone": "+91 98765-43210", "name": " Asha ", "tag_ids": [vip]}
    answer = staff.post("/contacts", body)
    assert answer.status_code == 201
    contact = answer.json()
    assert (contact["phone"], contact["name"]) == ("919876543210", "Asha")
    assert contact["consent_status"] == "none"
    assert contact["tags"] == [{"id": vip, "name": "VIP"}]
    assert db.one("select created_by from contacts") == staff.user.id
    query = "select user_id, record_id, details from audit_logs where action = 'contact.created'"
    assert db.rows(query) == [(staff.user.id, contact["id"], {})]  # who and what, not the number


def test_the_hash_is_saved_but_never_shown(db, app, staff):
    answer = staff.post("/contacts", {"phone": "9876543210"})
    saved = bytes(db.one("select phone_hash from contacts"))
    assert len(saved) == 32
    assert "hash" not in answer.text and saved.hex() not in answer.text


def test_one_number_is_saved_once_however_it_is_written(db, staff):
    staff.post("/contacts", {"phone": "9876543210", "name": "Asha"})
    answer = staff.post("/contacts", {"phone": "+91 98765 43210", "name": "Someone else"})
    assert (answer.status_code, error_code(answer)) == (422, "contact_exists")
    assert db.rows("select name from contacts") == [("Asha",)]


def test_one_number_sent_four_times_at_once_is_saved_once(db, staff):
    with ThreadPoolExecutor(4) as pool:
        send = lambda _: staff.post("/contacts", {"phone": "9876543210"}).status_code  # noqa: E731
        assert sorted(pool.map(send, range(4))) == [201, 422, 422, 422]


def test_an_unknown_tag_saves_nothing(db, staff, add_tag):
    body = {"phone": "9876543210", "tag_ids": [add_tag("VIP"), str(uuid4())]}
    assert error_code(staff.post("/contacts", body)) == "unknown_tag"
    assert db.one("select count(*) from contacts") == 0


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"phone": None},
        {"phone": 9876543210},
        {"phone": "12345"},
        {"phone": "+1 415 555 0100"},
        {"phone": "9" * 41},
        {"phone": "9876543210", "name": ""},
        {"phone": "9876543210", "name": "A\x00"},
        {"phone": "9876543210", "tag_ids": ["VIP"]},
        {"phone": "9876543210", "tag_ids": [str(uuid4()) for _ in range(21)]},
        {"phone": "9876543210", "consent_status": "granted"},
    ],
)
def test_wrong_input_saves_nothing(db, staff, body):
    answer = staff.post("/contacts", body)
    assert answer.status_code == 422
    assert "9876543210" not in answer.text
    assert db.one("select count(*) from contacts") == 0
