"""What customers write, who they are, and STOP."""

from datetime import UTC, datetime

import pytest
from factories import error_code

WHEN = "1767225600"


def text(body, phone="919876543210", wamid="wamid.in", **more):
    item = {"id": wamid, "timestamp": WHEN, "type": "text", "text": {"body": body}, **more}
    return {**item, "from": phone} if phone else item


def preference(value, phone="919876543210", **more):
    item = {"category": "marketing_messages", "value": value, "timestamp": int(WHEN), **more}
    return {**item, "wa_id": phone} if phone else item


def consent(db):
    return db.rows("select phone, consent_status from contacts order by phone")


def test_a_reply_is_saved_with_the_message_it_answers(sent, news, db):
    message_id = sent()
    news(messages=[text("What is the price?", context={"id": "wamid.9876543210"}, from_user_id="IN.1")])
    columns = (
        "contact_id, reply_to_message::text, message_type, body, from_user_id, received_at, reply_status"
    )
    contact = db.one("select id from contacts")
    when = datetime(2026, 1, 1, tzinfo=UTC)
    expected = (contact, message_id, "text", "What is the price?", "IN.1", when, "none")
    assert db.rows(f"select {columns} from inbound_messages") == [expected]  # noqa: S608
    assert db.rows("select consent_status, whatsapp_user_id from contacts") == [("granted", "IN.1")]
    assert db.one("select contact_id from webhook_events") == contact


def test_a_button(sent, news, db):
    sent()
    news(
        messages=[
            {"id": "w", "from": "919876543210", "type": "button", "button": {"text": "A", "payload": "B"}}
        ]
    )
    assert db.rows("select body, button_payload from inbound_messages") == [("A", "B")]


def test_who_wrote_this(sent, add_customer, news, db):
    sent()
    news(messages=[text("1", from_user_id="IN.1")])
    # Later the customer has a username and the phone number is missing.
    news(messages=[text("2", phone=None, wamid="w2", from_user_id="IN.1")])
    # Another customer with a username answers our message. We know neither the ID nor the number.
    sent(phone="9876543211")
    answer = {"from_user_id": "IN.2", "context": {"id": "wamid.9876543211"}}
    news(messages=[text("3", phone=None, wamid="w3", **answer)])
    news(messages=[text("4", phone="15550001111", wamid="w4")])
    query = (
        "select body, c.phone from inbound_messages left join contacts c on c.id = contact_id order by body"
    )
    assert db.rows(query) == [
        ("1", "919876543210"),
        ("2", "919876543210"),
        ("3", "919876543211"),
        ("4", None),
    ]


@pytest.mark.parametrize("body", ["STOP", " stop. ", "बंद करो"])
def test_stop(sent, add_campaign, act, news, staff, db, body):
    sent()
    act(add_campaign(), "confirm")
    news(messages=[text(body)])
    assert consent(db) == [("919876543210", "opted_out")]
    event = "select source, occurred_at, user_id from consent_events where action = 'opted_out'"
    assert db.rows(event) == [("whatsapp_reply", datetime(2026, 1, 1, tzinfo=UTC), None)]
    counts = dict(db.rows("select status, count(*) from messages group by 1"))
    assert counts == {"accepted": 1, "skipped": 1}
    contact = db.one("select id from contacts")
    answer = staff.post(f"/contacts/{contact}/consent", {"source": "website"})
    assert error_code(answer) == "opted_out"
    news(messages=[text("stop", wamid="again")])
    assert len(db.rows(event)) == 1


def test_a_stop_button(sent, news, db):
    sent()
    button = {"text": "Not interested", "payload": "STOP"}
    news(messages=[{"id": "w", "from": "919876543210", "type": "button", "button": button}])
    assert consent(db) == [("919876543210", "opted_out")]


def test_other_words_are_not_a_stop(sent, news, db):
    sent()
    news(messages=[text("Please don't stop these offers")])
    assert consent(db) == [("919876543210", "granted")]


def test_a_stop_from_a_number_that_is_added_later(news, add_contact, db):
    news(messages=[text("STOP")])
    assert db.one("select count(*) from suppressed_phones") == 1
    assert db.one("select count(*) from alerts") == 0
    add_contact(phone="9876543210")
    assert consent(db) == [("919876543210", "opted_out")]


def test_a_stop_from_nobody_we_can_name(news, db):
    news(messages=[text("STOP", phone=None, from_user_id="IN.9")])
    assert db.one("select alert_key from alerts") == "stop_from_unknown_person"


def test_stop_and_resume_inside_whatsapp(sent, news, db):
    sent()
    news(user_preferences=[preference("resume")])
    assert consent(db) == [("919876543210", "granted")]
    news(user_preferences=[preference("stop", phone="919876543210", user_id="IN.1")])
    assert consent(db) == [("919876543210", "opted_out")]
    assert db.one("select source from consent_events where action = 'opted_out'") == "whatsapp"
    news(user_preferences=[preference("resume", phone=None, user_id="IN.1")])
    assert consent(db) == [("919876543210", "opted_out")]  # only an admin can undo it
    news(user_preferences=[preference("stop", phone="919876543299")])
    assert db.one("select count(*) from suppressed_phones") == 1


def test_the_same_reply_is_saved_once(sent, news, deliver, process, db):
    sent()
    news(messages=[text("Hi")])
    news(messages=[text("Hi")])
    event = db.one("select id from webhook_events")
    db.rows("update webhook_events set processed_at = null")
    process(event, event, event, at_once=True)
    assert db.one("select count(*) from inbound_messages") == 1


def test_an_erased_customer_leaves_no_reply(sent, news, admin, db):
    sent()
    news(messages=[text("My address is 5 Park Street", from_user_id="IN.1")])
    contact = db.one("select id from contacts")
    admin.http.delete(f"/contacts/{contact}", headers={"X-CSRF-Token": admin.csrf}).raise_for_status()
    assert db.one("select count(*) from webhook_events") == 0
    columns = "body, from_phone, from_user_id, c.whatsapp_user_id"
    rows = db.rows(f"select {columns} from inbound_messages join contacts c on c.id = contact_id")  # noqa: S608
    assert rows == [(None, None, None, None)]


def test_replies_without_sense_are_finished_too(news, db):
    news(messages=[{"type": "text"}], user_preferences=[{"value": "stop", "category": "other"}])
    assert db.one("select count(*) from webhook_events where processed_at is null") == 0
