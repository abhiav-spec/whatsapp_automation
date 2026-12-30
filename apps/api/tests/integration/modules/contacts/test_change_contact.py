from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import psycopg
import pytest
from factories import error_code, wait_for_locks


def updates(db):
    return [
        row[0]
        for row in db.rows("select details from audit_logs where action = 'contact.updated' order by id")
    ]


def names(answer):
    return [tag["name"] for tag in answer.json()["tags"]]


def test_name_and_tags_change_alone_or_together(db, staff, add_contact, add_tag):
    vip, regular = add_tag("VIP"), add_tag("Regular")
    path = f"/contacts/{add_contact(name='Asha', tag_ids=[vip])['id']}"
    assert names(staff.patch(path, {"name": "Asha R"})) == ["VIP"]
    answer = staff.patch(path, {"tag_ids": [regular]})
    assert (answer.json()["name"], names(answer)) == ("Asha R", ["Regular"])
    answer = staff.patch(path, {"name": None, "tag_ids": []})
    assert (answer.json()["name"], names(answer)) == (None, [])
    assert updates(db) == [{"changed": ["name"]}, {"changed": ["tags"]}, {"changed": ["name", "tags"]}]


def test_the_same_values_record_nothing(db, staff, add_contact, add_tag):
    vip = add_tag("VIP")
    contact = add_contact(name="Asha", tag_ids=[vip])
    answer = staff.patch(f"/contacts/{contact['id']}", {"name": "Asha", "tag_ids": [vip]})
    assert answer.json() == contact
    assert updates(db) == []


def test_two_people_adding_one_tag_at_the_same_moment(db, database_url, staff, add_contact, add_tag):
    vip = add_tag("VIP")
    path = f"/contacts/{add_contact()['id']}"
    with psycopg.connect(database_url) as holder, ThreadPoolExecutor(2) as pool:
        holder.execute("select 1 from contacts for update")
        answers = [pool.submit(staff.patch, path, {"tag_ids": [vip]}) for _ in range(2)]
        wait_for_locks(db, 2)
        holder.rollback()
        assert [answer.result().status_code for answer in answers] == [200, 200]
    assert db.one("select count(*) from contact_tags") == 1


def test_an_unknown_tag_changes_nothing(staff, add_contact):
    contact = add_contact(name="Asha")
    path = f"/contacts/{contact['id']}"
    assert error_code(staff.patch(path, {"name": "New", "tag_ids": [str(uuid4())]})) == "unknown_tag"
    assert staff.get(path).json()["name"] == "Asha"


@pytest.mark.parametrize(
    "body",
    [{}, {"phone": "9876543210"}, {"consent_status": "granted"}, {"tag_ids": None}, {"name": " "}],
)
def test_other_changes_are_refused(staff, add_contact, body):
    assert staff.patch(f"/contacts/{add_contact()['id']}", body).status_code == 422


@pytest.fixture
def erase(admin):
    return lambda contact_id: admin.http.delete(
        f"/contacts/{contact_id}", headers={"X-CSRF-Token": admin.csrf}
    ).status_code


def test_erasing_removes_the_personal_data_everywhere(db, admin, staff, add_contact, add_tag, erase):
    contact = add_contact(name="Asha", phone="9876543210", tag_ids=[add_tag("VIP")])
    assert erase(contact["id"]) == 204
    row = db.rows("select name, phone, phone_hash, erased_at is not null from contacts")
    assert row == [(None, None, None, True)]
    assert db.one("select count(*) from contact_tags") == 0
    assert staff.get(f"/contacts/{contact['id']}").status_code == 404
    assert staff.patch(f"/contacts/{contact['id']}", {"name": "x"}).status_code == 404
    assert staff.get("/contacts").json()["total"] == 0
    assert "Asha" not in admin.get("/contacts/export").text
    assert erase(contact["id"]) == 404
    logs = db.rows("select user_id, action, details from audit_logs where action like 'contact.%%'")
    assert (admin.user.id, "contact.erase", {}) in logs
    assert "9876543210" not in str(logs) and "Asha" not in str(logs)


def test_a_person_who_said_stop_stays_blocked_after_erasing(db, staff, add_contact, erase):
    contact = add_contact(phone="9876543210")
    db.rows(
        "insert into consent_events (contact_id, action, source) values (%s, 'opted_out', 'whatsapp_reply')",
        contact["id"],
    )
    erase(contact["id"])
    again = staff.post("/contacts", {"phone": "+91 98765 43210"})
    assert again.json()["consent_status"] == "opted_out"


def test_a_person_who_did_not_say_stop_can_be_added_again(db, staff, add_contact, erase):
    erase(add_contact(phone="9876543210")["id"])
    assert db.one("select count(*) from suppressed_phones") == 0
    assert staff.post("/contacts", {"phone": "9876543210"}).json()["consent_status"] == "none"
