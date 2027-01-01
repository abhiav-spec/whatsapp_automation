"""Customers who need a person."""

import time
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

import psycopg
import pytest
from factories import error_code, wait_for_locks


@pytest.fixture
def add_follow_up(add_contact, db):
    def add(assigned_to=None, contact=None, reason="asked_for_person") -> str:
        contact = contact or add_contact()["id"]
        query = "insert into follow_ups (contact_id, assigned_to, reason) values (%s, %s, %s) returning id"
        return str(db.one(query, contact, assigned_to, reason))

    return add


@pytest.fixture
def add_message(db):
    def add(contact, body, seconds_ago=0, reply=None) -> None:
        db.rows(
            "insert into inbound_messages (wamid, contact_id, message_type, body, reply_text, received_at,"
            " created_at) select %s, %s, 'text', %s, %s, t, t"
            " from (select now() - %s * interval '1 second' t) x",
            str(uuid4()),
            contact,
            body,
            reply,
            seconds_ago,
        )

    return add


def items(browser, **query):
    answer = browser.get("/follow-ups", params=query)
    assert answer.status_code == 200, answer.text
    return answer.json()["items"]


def ids(browser, **query):
    return [item["id"] for item in items(browser, **query)]


def close(browser, follow_up, note="Called, comes on Sunday"):
    return browser.post(f"/follow-ups/{follow_up}/close", {"note": note})


def test_what_staff_see(staff, add_contact, add_follow_up, add_message, db):
    contact = add_contact(name="Asha", phone="9876543210")["id"]
    add_message(contact, "price", 60, "See the list")
    add_message(contact, "call me")
    follow_up = add_follow_up(staff.user.id, contact)
    (item,) = items(staff)
    for message in item["messages"]:
        del message["received_at"]
    del item["created_at"]
    assert item == {
        "id": follow_up,
        "reason": "asked_for_person",
        "status": "open",
        "contact_id": contact,
        "customer_name": "Asha",
        "customer_phone": "919876543210",
        "consent_status": "none",
        "assigned_to": str(staff.user.id),
        "assigned_to_name": db.one("select name from users where id = %s", staff.user.id),
        "note": None,
        "closed_at": None,
        "messages": [
            {"type": "text", "text": "call me", "our_reply": None},
            {"type": "text", "text": "price", "our_reply": "See the list"},
        ],
    }


def test_staff_see_and_close_only_their_own(staff, other_staff, admin, add_follow_up, db):
    mine, other, nobody = (add_follow_up(who) for who in (staff.user.id, other_staff.user.id, None))
    assert ids(staff) == [mine]
    assert ids(other_staff) == [other]
    assert ids(staff, assigned_to=str(other_staff.user.id)) == []
    assert ids(staff, assigned_to="nobody") == []
    assert ids(admin) == [mine, other, nobody]  # who waits longest comes first
    assert ids(admin, assigned_to=str(other_staff.user.id)) == [other]
    assert ids(admin, assigned_to="nobody") == [nobody]
    for follow_up in (other, nobody, str(uuid4())):
        answer = close(staff, follow_up)
        assert (answer.status_code, error_code(answer)) == (404, "not_found")
    assert db.one("select count(*) from follow_ups where status = 'closed'") == 0
    assert close(staff, mine).status_code == 204
    assert close(admin, other).status_code == 204


def test_close(staff, admin, add_follow_up, db):
    follow_up = add_follow_up(staff.user.id)
    for note in ("", "   ", "x" * 501, "a\x00b"):
        assert error_code(close(staff, follow_up, note)) == "wrong_input"
    assert error_code(staff.post(f"/follow-ups/{follow_up}/close", {})) == "wrong_input"
    assert ids(staff) == [follow_up]
    assert close(staff, follow_up, " Wants 2 pieces\nSunday ").status_code == 204
    assert ids(staff) == []
    (closed,) = items(staff, status="closed")
    assert (closed["id"], closed["note"]) == (follow_up, "Wants 2 pieces\nSunday")
    assert closed["closed_at"]
    again = close(admin, follow_up, "Another note")
    assert (again.status_code, error_code(again)) == (422, "already_closed")
    saved = db.rows("select note, closed_by from follow_ups")
    assert saved == [("Wants 2 pieces\nSunday", staff.user.id)]
    log = "select user_id, record_id, details from audit_logs where action = 'follow_up.closed'"
    assert db.rows(log) == [(staff.user.id, follow_up, {})]  # never the note


def test_two_people_close_at_the_same_moment(staff, admin, add_follow_up, db, database_url):
    follow_up = add_follow_up(staff.user.id)
    with ThreadPoolExecutor() as pool, psycopg.connect(database_url) as blocker:
        blocker.execute("select 1 from follow_ups for update")
        waiting = [pool.submit(close, browser, follow_up) for browser in (staff, admin)]
        wait_for_locks(db, 2)
        blocker.rollback()
        answers = [answer.result() for answer in waiting]
    assert sorted(answer.status_code for answer in answers) == [204, 422]
    assert db.one("select count(*) from audit_logs where action = 'follow_up.closed'") == 1


def test_ten_messages_of_the_right_customer(staff, add_contact, add_follow_up, add_message):
    first, second = (add_contact()["id"] for _ in range(2))
    for number in (5, 11, 0, 8, 2, 10, 7, 1, 9, 3, 6, 4):
        add_message(first, f"first {number}", 100 - number)
    add_message(second, "second")
    add_follow_up(staff.user.id, first)
    add_follow_up(staff.user.id, second)
    add_follow_up(staff.user.id)
    texts = [[message["text"] for message in item["messages"]] for item in items(staff)]
    assert texts == [[f"first {number}" for number in range(11, 1, -1)], ["second"], []]


def test_later_messages_do_not_belong_to_a_closed_one(staff, add_contact, add_follow_up, add_message):
    contact = add_contact()["id"]
    add_message(contact, "before", 5)
    close(staff, add_follow_up(staff.user.id, contact))
    add_message(contact, "after")
    (closed,) = items(staff, status="closed")
    assert [message["text"] for message in closed["messages"]] == ["before"]


def test_pages_and_order(staff, add_follow_up):
    all_ids = [add_follow_up(staff.user.id) for _ in range(3)]
    page = staff.get("/follow-ups", params={"page": 2, "page_size": 2}).json()
    assert ([item["id"] for item in page["items"]], page["total"]) == (all_ids[2:], 3)
    for follow_up in all_ids:
        close(staff, follow_up)
    assert ids(staff, status="closed") == all_ids[::-1]
    assert error_code(staff.get("/follow-ups", params={"assigned_to": "me"})) == "wrong_input"
    assert error_code(staff.get("/follow-ups", params={"status": "late"})) == "wrong_input"


def test_without_login(open_browser, add_follow_up):
    browser = open_browser("staff")
    assert browser.get("/follow-ups").status_code == 401
    assert close(browser, add_follow_up()).status_code == 401


def test_an_erased_customer(staff, admin, add_contact, add_follow_up, add_message):
    contact = add_contact(name="Asha")["id"]
    add_message(contact, "My secret")
    add_follow_up(staff.user.id, contact)
    admin.http.delete(f"/contacts/{contact}", headers={"X-CSRF-Token": admin.csrf}).raise_for_status()
    (closed,) = items(staff, status="closed")
    assert (closed["customer_name"], closed["customer_phone"]) == (None, None)
    assert closed["messages"][0]["text"] is None


def test_from_call_me_to_closed(staff, admin, sent, news, meta):
    """The whole way: the software answers, a person takes over, then the software answers again."""

    def write(body) -> int:
        before = len(meta.sent)
        item = {"id": str(uuid4()), "from": "919876543210", "timestamp": str(int(time.time()))}
        news(messages=[{**item, "type": "text", "text": {"body": body}}])
        return len(meta.sent) - before

    for name, action, keywords in (("Call", "handover", ["call me"]), ("Price", "reply", ["price"])):
        rule = {"name": name, "action": action, "keywords": keywords, "reply_text": "x"}
        assert admin.post("/auto-replies", rule).status_code == 201
    sent()
    assert write("call me") == 1
    assert write("price") == 0
    (item,) = items(staff)
    assert UUID(item["assigned_to"]) == staff.user.id
    assert [message["text"] for message in item["messages"]] == ["price", "call me"]
    assert close(staff, item["id"]).status_code == 204
    assert write("price") == 1
