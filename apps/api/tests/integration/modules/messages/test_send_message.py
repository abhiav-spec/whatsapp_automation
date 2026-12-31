"""One message: every check before it is sent, and every answer from Meta."""

import json
from datetime import timedelta

import psycopg
import pytest
from factories import error_code
from fake_meta.server import TOKEN

from modules.messages.jobs.mark_stuck_messages_job import mark_stuck_messages_job
from modules.messages.services import send_message_service


def only(db, columns="status"):
    [row] = db.rows(f"select {columns} from messages")  # noqa: S608 - fixed names
    return row if len(row) > 1 else row[0]


def test_an_accepted_message(ready, add_customer, send_waiting, meta, db):
    ready()
    phone, message_id = db.rows(
        "select c.phone, m.id::text from messages m join contacts c on c.id = contact_id"
    )[0]
    send_waiting()
    assert meta.sent == [
        {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": phone,
            "type": "template",
            "template": {
                "name": "offer",
                "language": {"code": "en"},
                "components": [
                    {
                        "type": "body",
                        "parameters": [{"type": "text", "text": "friend"}, {"type": "text", "text": "20%"}],
                    }
                ],
            },
            "biz_opaque_callback_data": message_id,
        }
    ]
    assert only(db, "status, wamid, attempts") == ("accepted", "wamid.1", 1)
    assert only(db, "accepted_at is not null and send_started_at is not null and error_code is null")


@pytest.mark.parametrize("at_once", [True, False])
def test_a_task_that_comes_twice_is_sent_once(ready, send, meta, db, at_once):
    ready()
    message_id = only(db, "id")
    if at_once:
        meta.delay = 0.2
        send(*[message_id] * 5)
    else:
        send(message_id)
        send(message_id)
    assert len(meta.sent) == 1
    assert only(db) == "accepted"


@pytest.mark.parametrize(("body", "status"), [("<html>", 502), ("{}", 200), ('{"messages": [{}]}', 200)])
def test_an_unclear_answer_is_never_sent_again(ready, send, publish, meta, db, body, status):
    ready()
    message_id = only(db, "id")
    meta.answer_raw(body, status)
    send(message_id)
    assert only(db) == "unknown"
    meta.answer()
    send(message_id)
    assert publish() == []
    assert len(meta.sent) == 1


def test_no_answer_in_time_is_unclear(ready, send_waiting, meta, db, monkeypatch):
    monkeypatch.setattr("shared.whatsapp.client.SEND_TIMEOUT", 0.2)
    meta.delay = 1
    ready()
    send_waiting()
    assert (only(db), len(meta.sent)) == ("unknown", 1)


def test_without_a_connection_it_is_tried_again(ready, send, settings, meta, db):
    ready()
    offline = settings.model_copy(update={"graph_api_address": "http://127.0.0.1:1"})
    send(only(db, "id"), settings=offline)
    assert only(db, "status, published_at") == ("queued", None)
    assert timedelta(seconds=50) < only(db, "next_attempt_at - now()") < timedelta(seconds=61)
    send(only(db, "id"))
    assert only(db) == "accepted"


def test_a_crash_after_sending_does_not_send_again(ready, send, run_job, meta, db, monkeypatch):
    async def crash(*_):
        raise ConnectionError

    ready()
    message_id = only(db, "id")
    with monkeypatch.context() as patch, pytest.raises(ConnectionError):
        patch.setattr(send_message_service, "save_accepted", crash)
        send(message_id)
    send(message_id)
    assert (only(db), len(meta.sent)) == ("sending", 1)
    run_job(mark_stuck_messages_job)
    assert only(db) == "sending"  # it could still be on its way
    db.rows("update messages set send_started_at = now() - interval '6 minutes'")
    run_job(mark_stuck_messages_job)
    assert only(db) == "unknown"


@pytest.mark.parametrize("code", [131026, 131049, 130472, 132012])
def test_an_error_about_one_customer(ready, send_waiting, meta, db, code):
    ready(2)
    meta.fail(code)
    send_waiting()
    rows = db.rows("select status, error_code, failed_at is not null from messages")
    assert rows == [("failed", code, True)] * 2
    assert db.one("select status from campaigns") == "sending"
    assert db.one("select count(*) from alerts") == 0


@pytest.mark.parametrize(
    ("code", "waits"),
    [(131000, [1, 5]), (131016, [1, 5]), (130429, [1, 5, 15, 60]), (131056, [1, 5, 15, 60])],
)
def test_trying_later(ready, send, meta, db, code, waits):
    ready()
    meta.fail(code)
    message_id = only(db, "id")
    for minutes in waits:
        db.rows("update messages set published_at = now()")
        send(message_id)
        status, published, wait = only(db, "status, published_at, next_attempt_at - now()")
        assert (status, published) == ("queued", None)
        assert timedelta(minutes=minutes - 0.2) < wait <= timedelta(minutes=minutes)
    send(message_id)
    assert only(db, "status, error_code, attempts") == ("failed", code, len(waits) + 1)


@pytest.mark.parametrize(
    ("code", "reason"),
    [
        (190, "token_expired"),
        (131042, "payment_problem"),
        (368, "account_restricted"),
        (131048, "number_restricted"),
    ],
)
def test_a_serious_error_stops_everything(ready, send, publish, meta, db, code, reason):
    ready(2)
    first, second = (row[0] for row in db.rows("select id from messages"))
    meta.fail(code, 401)
    send(first)
    assert db.rows("select sending_paused, pause_reason from whatsapp_account") == [(True, reason)]
    assert db.one("select alert_key from alerts") == reason
    meta.answer()
    send(first, second)
    assert publish() == []
    assert len(meta.sent) == 1
    assert db.rows("select status, published_at from messages") == [("queued", None)] * 2
    db.rows("update whatsapp_account set sending_paused = false, pause_reason = null, paused_at = null")
    assert set(publish()) == {first, second}


@pytest.mark.parametrize("code", [132001, 132015])
def test_a_template_error_pauses_the_campaign(staff, ready, send, meta, db, act, code):
    campaign = ready(2)
    first, second = (row[0] for row in db.rows("select id from messages"))
    meta.fail(code)
    send(first)
    details = staff.get(f"/campaigns/{campaign}").json()
    assert (details["status"], details["pause_reason"]) == ("paused", "template_problem")
    assert details["messages"] == {"queued": 2}
    assert db.one("select alert_key from alerts") == f"campaign:{campaign}"
    meta.answer()
    send(second)
    assert len(meta.sent) == 1
    act(campaign, "resume")
    send(first, second)
    assert staff.get(f"/campaigns/{campaign}").json()["messages"] == {"accepted": 2}


@pytest.mark.parametrize("code", [100, 10, 999999, None])
def test_an_unknown_error_costs_one_message_only(staff, ready, send, meta, db, code):
    campaign = ready(2)
    first, second = (row[0] for row in db.rows("select id from messages"))
    meta.fail(code)
    send(first)
    send(second)
    details = staff.get(f"/campaigns/{campaign}").json()
    assert (details["status"], details["pause_reason"]) == ("paused", "unknown_error")
    assert details["messages"] == {"failed": 1, "queued": 1}


def test_meta_says_that_the_customer_stopped(staff, ready, send, meta, db):
    ready()
    meta.fail(131050)
    send(only(db, "id"))
    assert only(db, "status, error_code") == ("failed", 131050)
    contact = str(only(db, "contact_id"))
    details = staff.get(f"/contacts/{contact}").json()
    assert details["consent_status"] == "opted_out"
    query = "select user_id, details from audit_logs where action = 'consent.opted_out'"
    assert db.rows(query) == [(None, {"source": "whatsapp"})]
    assert error_code(staff.post(f"/contacts/{contact}/consent", {"source": "website"})) == "opted_out"


def test_a_stop_after_the_queue(staff, ready, send, meta, db):
    ready()
    message_id = only(db, "id")
    staff.post(f"/contacts/{only(db, 'contact_id')}/opt-out", {"source": "phone_call"})
    send(message_id)
    assert meta.sent == []
    assert only(db, "status, skip_reason") == ("skipped", "opted_out")


def test_a_stop_that_missed_the_message_still_counts(staff, ready, send, meta, db, database_url):
    ready()
    message_id, contact = only(db, "id, contact_id")
    with psycopg.connect(database_url) as other:
        other.execute("select 1 from messages for update")  # so the STOP cannot skip it
        assert staff.post(f"/contacts/{contact}/opt-out", {"source": "phone_call"}).status_code == 200
    assert only(db) == "queued"
    send(message_id)
    assert (meta.sent, only(db, "status, skip_reason")) == ([], ("skipped", "opted_out"))


def test_a_customer_who_is_erased_while_the_message_is_on_its_way(admin, ready, send, meta, db):
    ready()
    contact = only(db, "contact_id")

    def erase():
        meta.while_answering = None
        admin.http.delete(f"/contacts/{contact}", headers={"X-CSRF-Token": admin.csrf}).raise_for_status()

    meta.while_answering = erase
    send(only(db, "id"))
    # Meta's ID can contain the phone number.
    assert only(db, "status, wamid, variables") == ("accepted", None, {})


def test_paused_and_cancelled_campaigns(ready, send, act, publish, meta, db):
    campaign = ready()
    message_id = only(db, "id")
    assert publish() == [message_id]
    act(campaign, "pause")
    send(message_id)
    assert only(db, "status, published_at") == ("queued", None)
    assert publish() == []
    act(campaign, "resume")
    assert publish() == [message_id]
    act(campaign, "cancel")
    send(message_id)
    assert meta.sent == []
    assert only(db, "status, skip_reason") == ("skipped", "campaign_cancelled")


def test_a_message_that_the_cancelling_missed(ready, send, meta, db):
    ready()
    db.rows("update campaigns set status = 'cancelled'")
    send(only(db, "id"))
    assert (meta.sent, only(db, "status, skip_reason")) == ([], ("skipped", "campaign_cancelled"))


def test_cancelling_while_meta_answers(ready, send, act, meta, db):
    campaign = ready()
    meta.fail(100)
    meta.while_answering = lambda: act(campaign, "cancel")
    send(only(db, "id"))
    assert only(db) == "failed"
    assert db.rows("select status, pause_reason from campaigns") == [("cancelled", None)]


def test_two_campaigns_at_once_keep_the_weekly_limit(add_customer, add_campaign, act, send_waiting, meta, db):
    add_customer()
    for _ in range(4):
        act(add_campaign(), "confirm")
    meta.delay = 0.2
    send_waiting()
    assert len(meta.sent) == 2
    counts = db.rows("select status, skip_reason, count(*) from messages group by 1, 2 order by 1")
    assert sorted(counts, key=str) == sorted([("accepted", None, 2), ("skipped", "weekly_limit", 2)], key=str)


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ("status = 'PAUSED'", "template_problem"),
        ("body = 'Hi {{1}}, get {{2}} off today.'", "template_changed"),
        ("body = 'Hi {{1}}, get {{2}} off.{{3}}'", "template_changed"),
    ],
)
def test_the_template_is_checked_again(staff, ready, send, meta, db, change, reason):
    campaign = ready()
    db.rows(f"update templates set {change}")  # noqa: S608
    send(only(db, "id"))
    assert (meta.sent, only(db)) == ([], "queued")
    assert staff.get(f"/campaigns/{campaign}").json()["pause_reason"] == reason
    answer = staff.post(f"/campaigns/{campaign}/resume")
    assert error_code(answer) == reason


@pytest.fixture
def test_message(staff, add_customer, add_campaign, db):
    add_customer(phone="9876543210")
    campaign = add_campaign()
    assert staff.post(f"/campaigns/{campaign}/test", {"phone": "9876543210"}).status_code == 202
    return campaign


def test_a_test_message_is_sent_from_a_draft(staff, test_message, publish, send, meta, db):
    message_id = only(db, "id")
    assert publish() == [message_id]
    send(message_id)
    assert (len(meta.sent), only(db)) == (1, "accepted")
    assert staff.get(f"/campaigns/{test_message}").json()["status"] == "draft"


@pytest.mark.parametrize("code", [132001, 100])
def test_a_refused_test_does_not_touch_the_campaign(staff, test_message, send, meta, db, code):
    meta.fail(code)
    send(only(db, "id"))
    assert only(db, "status, error_code") == ("failed", code)
    assert staff.get(f"/campaigns/{test_message}").json()["status"] == "draft"
    assert db.one("select count(*) from alerts") == 0


def test_a_test_with_a_bad_template(test_message, send, meta, db):
    db.rows("update templates set status = 'PAUSED'")
    send(only(db, "id"))
    assert (meta.sent, only(db, "status, skip_reason")) == ([], ("skipped", "template_problem"))


def test_an_old_test_is_not_sent(test_message, publish, db):
    db.rows("update messages set created_at = now() - interval '61 minutes'")
    assert publish() == []
    assert only(db, "status, skip_reason") == ("skipped", "test_expired")


def test_nothing_private_in_the_log(ready, send_waiting, meta, db, caplog):
    ready()
    phone = db.one("select phone from contacts")
    meta.fail(190, 401)
    send_waiting()
    saved = json.dumps(db.rows("select to_jsonb(m) from messages m"))
    assert "Meta error 190" in caplog.text
    for secret in (TOKEN, "Secret text", phone):
        assert secret not in caplog.text + saved
