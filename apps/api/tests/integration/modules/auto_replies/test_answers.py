"""The customer writes, and the right thing happens."""

import json
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from fake_meta.server import PHONE_NUMBER_ID

from modules.webhooks.jobs.delete_old_events_job import delete_old_events_job

PHONE = "919876543210"
STOP_TEXT = "You will not get any more offers from us."


def test_a_keyword(rules, customer, write, meta, db, replies, follow_ups):
    assert write("Offer please") == ["20% off"]
    message = db.one("select id from inbound_messages")
    assert meta.sent == [
        {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": PHONE,
            "type": "text",
            "text": {"body": "20% off"},
            "biz_opaque_callback_data": str(message),
        }
    ]
    assert meta.requests[-1]["path"] == f"/v25.0/{PHONE_NUMBER_ID}/messages"
    assert replies() == [("Offer please", "accepted", None)]
    columns = "rule_id::text, reply_text, reply_wamid, replied_at > now() - interval '1 minute'"
    saved = db.rows(f"select {columns} from inbound_messages")  # noqa: S608
    assert saved == [(rules["Offer"]["id"], "20% off", "wamid.1", True)]
    assert follow_ups() == []


def test_interested(rules, customer, write, db):
    query = "select last_interested_at from contacts"
    assert write("price") == ["See the list"]
    assert db.one(query) is None
    write("offer")
    newest = db.one(query)
    assert datetime.now(UTC) - newest < timedelta(minutes=1)
    write("offer", ago=3600)  # came late
    assert db.one(query) == newest


def test_a_button(rules, customer, write):
    button = {"type": "button", "button": {"text": "Show me", "payload": "OFFER"}}
    assert write(**button) == ["20% off"]


def test_switched_off(rules, customer, write, admin):
    admin.patch(f"/auto-replies/{rules['Offer']['id']}", {"is_active": False})
    assert write("offer") == ["OFFER, PRICE or CALL ME?"]


def test_the_menu_once_then_a_person(rules, customer, write, follow_ups, staff, db):
    assert write("hello") == ["OFFER, PRICE or CALL ME?"]
    assert write("thanks 🙏") == []
    assert follow_ups() == []
    assert write("hm?") == []
    assert follow_ups() == [("no_match", "open", None)]
    assert write("offer") == []  # a person takes care now
    change = "update follow_ups set status = 'closed', note = 'Called', closed_at = now(), closed_by = %s"
    db.rows(change, staff.user.id)
    assert write("hello again") == ["OFFER, PRICE or CALL ME?"]


def test_the_menu_again_after_a_keyword_or_a_day(rules, customer, write, db):
    menu = ["OFFER, PRICE or CALL ME?"]
    assert write("hello") == menu
    assert write("price") == ["See the list"]
    assert write("hello") == menu
    db.rows("update inbound_messages set created_at = created_at - interval '25 hours'")
    assert write("hello") == menu


def test_a_photo_gets_the_menu_and_a_reaction_nothing(rules, customer, write, follow_ups):
    assert write(type="reaction", reaction={"emoji": "👍", "message_id": "x"}) == []
    assert write(type="sticker", sticker={"id": "1"}) == []
    assert write(type="system", system={"body": "changed number"}) == []
    assert write(type="image", image={"id": "1"}) == ["OFFER, PRICE or CALL ME?"]
    assert follow_ups() == []


def test_without_a_menu_a_person_looks(customer, write, follow_ups):
    assert write("hello") == []
    assert follow_ups() == [("no_match", "open", None)]


def test_hindi(add_rule, rules, customer, write):
    add_rule({"name": "मेनू", "action": "menu", "language": "hi", "reply_text": "कृपया चुनें"})
    assert write("नमस्ते") == ["कृपया चुनें"]


def test_call_me(rules, sent, staff, write, follow_ups, db):
    sent()
    assert write("Call me") == ["We will call you"]
    assert follow_ups() == [("asked_for_person", "open", staff.user.id)]
    contact, message = db.rows("select contact_id, id from inbound_messages")[0]
    assert db.rows("select contact_id, inbound_message_id from follow_ups") == [(contact, message)]
    assert write("call me") == []
    assert len(follow_ups()) == 1


def test_call_me_is_handled_before_an_earlier_question(
    rules, customer, deliver, process, incoming, meta, db, follow_ups, replies
):
    """Two messages in the same second. The question is not lost: staff see it with the follow-up."""
    deliver(messages=[incoming("price"), incoming("call me")])
    first, second = (row[0] for row in db.rows("select id from webhook_events order by id"))
    process(second, first)
    assert [message["text"]["body"] for message in meta.sent] == ["We will call you"]
    assert len(follow_ups()) == 1
    assert ("price", "none", None) in replies()


def test_who_gets_the_follow_up(rules, sent, staff, write, follow_ups, db):
    message = sent()
    # The answered message counts, however old it is.
    db.rows("update messages set send_started_at = now() - interval '8 days'")
    wamid = db.one("select wamid from messages where id = %s", UUID(message))
    write("call me", context={"id": wamid})
    assert follow_ups()[0][2] == staff.user.id
    db.rows("delete from follow_ups")
    write("call me")  # nothing was sent in the last 7 days
    assert follow_ups()[0][2] is None
    db.rows("delete from follow_ups")
    db.rows("update users set is_active = false where id = %s", staff.user.id)
    write("call me", context={"id": wamid})
    assert follow_ups()[0][2] is None


def test_stop_is_confirmed_once(rules, customer, write, follow_ups, db):
    assert write("STOP") == [STOP_TEXT]
    action = "select action::text from auto_reply_rules r join inbound_messages m on m.rule_id = r.id"
    assert db.one(action) == "opt_out"
    assert write("stop") == []
    assert db.one("select consent_status::text from contacts") == "opted_out"
    assert write("hello") == []  # no menu after a STOP
    assert write("please, I said stop it now") == []
    assert follow_ups() == []
    assert write("price") == ["See the list"]  # but a question gets its answer
    assert write("call me") == ["We will call you"]


def test_stop_works_with_an_open_follow_up_and_after_many_messages(rules, customer, write, db):
    for _ in range(6):
        write("price")
    assert db.one("select reason from follow_ups") == "too_many_messages"
    assert write("STOP") == [STOP_TEXT]


def test_a_stop_word_of_the_admin(add_rule, customer, write, db):
    add_rule({"name": "Bye", "action": "opt_out", "keywords": ["leave me"], "reply_text": "Goodbye"})
    assert write("Leave me!") == ["Goodbye"]
    assert db.one("select consent_status::text from contacts") == "opted_out"


def test_perhaps_a_stop(rules, customer, write, follow_ups, db):
    assert write("stop sending this offer to me") == []
    assert follow_ups() == [("may_be_stop", "open", None)]
    assert db.one("select consent_status::text from contacts") == "granted"


def test_five_replies_in_an_hour(rules, customer, write, follow_ups, replies, db):
    for _ in range(5):
        assert write("price") == ["See the list"]
    assert write("price") == []
    assert follow_ups() == [("too_many_messages", "open", None)]
    db.rows("delete from follow_ups")
    db.rows("update inbound_messages set created_at = created_at - interval '61 minutes'")
    assert write("price") == ["See the list"]


def test_the_limit_is_for_one_customer(rules, customer, add_customer, write):
    add_customer(phone="9876543211")
    for _ in range(5):
        write("price")
    assert write("price", phone="919876543211") == ["See the list"]


def test_too_late(rules, customer, write, follow_ups, replies, db):
    day = 24 * 3600
    assert write("price", ago=day - 900) == ["See the list"]
    assert write("price", ago=day - 500) == []
    assert follow_ups() == [("too_late", "open", None)]
    assert replies()[1] == ("price", "none", None)
    assert db.one("select count(*) from inbound_messages where rule_id is not null") == 2


def test_a_late_stop_counts_but_is_not_confirmed(customer, write, db):
    assert write("stop", ago=3 * 24 * 3600) == []
    assert db.one("select consent_status::text from contacts") == "opted_out"


def test_many_messages_at_once(rules, customer, deliver, process, incoming, meta, follow_ups):
    deliver(messages=[incoming("price") for _ in range(9)])
    process(at_once=True)
    assert len(meta.sent) == 5
    assert follow_ups() == [("too_many_messages", "open", None)]


def test_one_message_gets_one_reply(rules, customer, news, incoming, process, meta, db):
    message = incoming("price")
    news(messages=[message])
    news(messages=[message])
    event = db.one("select id from webhook_events")
    process(event, event, at_once=True)
    # Even if the event was deleted long ago and Meta sends it once more.
    db.rows("delete from webhook_events")
    news(messages=[message])
    assert len(meta.sent) == 1


class TestStrangers:
    """People who are not in the customer list."""

    def test_keywords_and_menu(self, rules, write, db, follow_ups):
        assert write("price") == ["See the list"]
        assert write("hello") == ["OFFER, PRICE or CALL ME?"]
        assert write("hello") == []
        assert write("offer") == ["20% off"]
        assert write("stop that offer now") == []
        assert db.one("select count(*) from contacts") == 0
        assert follow_ups() == []

    def test_the_limit(self, rules, deliver, process, incoming, meta, write):
        deliver(messages=[incoming("price") for _ in range(9)])
        process(at_once=True)
        assert len(meta.sent) == 5
        assert write("price", phone="919876543211") == ["See the list"]

    def test_only_a_user_id(self, rules, write, meta, db):
        for number in range(6):
            write("price", phone=None, from_user_id=f"IN.{number}")
        assert len(meta.sent) == 6  # six people, not one
        for _ in range(5):
            write("price", phone=None, from_user_id="IN.0")
        assert len(meta.sent) == 6 + 4  # the limit holds for each of them
        assert meta.sent[0]["recipient"] == "IN.0"
        assert "to" not in meta.sent[0]
        assert write("call me", phone=None, from_user_id="IN.1") == ["We will call you"]
        assert db.one("select alert_key from alerts") == "call_without_number"

    def test_call_me_adds_a_customer_without_consent(self, rules, write, staff, db, follow_ups):
        assert write("call me", from_user_id="IN.1") == ["We will call you"]
        assert follow_ups() == [("asked_for_person", "open", None)]
        columns = "id, phone, consent_status::text, created_by, whatsapp_user_id"
        (row,) = db.rows(f"select {columns} from contacts")  # noqa: S608
        assert row[1:] == (PHONE, "none", None, "IN.1")
        assert db.one("select contact_id from inbound_messages") == row[0]
        assert db.one("select contact_id from webhook_events") == row[0]
        log = "select record_id, user_id, details from audit_logs where action = 'contact.created'"
        assert db.rows(log) == [(str(row[0]), None, {"source": "whatsapp"})]
        assert staff.get(f"/contacts/{row[0]}").json()["phone"] == PHONE

    def test_after_a_stop_the_new_customer_is_opted_out(self, rules, write, db):
        assert write("stop") == [STOP_TEXT]
        assert write("stop") == []
        write("call me")
        assert db.one("select consent_status::text from contacts") == "opted_out"

    def test_their_messages_are_deleted_after_30_days(self, rules, customer, write, run_job, db):
        write("price")
        write("price", phone="919876543211")
        write("hello", phone="919876543212")
        db.rows("update inbound_messages set created_at = now() - interval '31 days' where body = 'price'")
        run_job(delete_old_events_job)
        left = db.rows("select from_phone from inbound_messages order by 1")
        assert left == [(PHONE,), ("919876543212",)]


@pytest.mark.parametrize("missing", ["from", "id"])
def test_strange_messages_break_nothing(rules, news, incoming, meta, db, missing):
    message = incoming("price")
    del message[missing]
    news(messages=[message])
    assert meta.sent == []
    assert db.one("select count(*) from webhook_events where processed_at is null") == 0


def test_no_text_of_customers_in_the_logs(rules, customer, write, caplog, meta):
    meta.fail(131026)
    write("price 919876543210")
    assert "9876543210" not in caplog.text
    assert "price" not in caplog.text
    assert json.dumps(PHONE) not in caplog.text
