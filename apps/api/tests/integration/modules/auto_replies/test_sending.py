"""Faults while a reply is sent, news about it, and all programs together."""

import asyncio
import time
from uuid import UUID

import pytest

from modules.auto_replies.jobs.mark_stuck_replies_job import mark_stuck_replies_job
from modules.auto_replies.services import send_reply_service
from workers import dispatcher, event_processor

FAILED = [("reply_failed", "open", None)]


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(send_reply_service, "WAIT_BEFORE_RETRY", (0, 0))


@pytest.fixture
def status(news, db):
    """Meta's news about our newest reply."""

    def run(value, **more) -> None:
        reply = db.one("select id::text from inbound_messages order by created_at desc limit 1")
        news(
            statuses=[
                {
                    "id": "wamid.late",
                    "status": value,
                    "timestamp": "1767225600",
                    "recipient_id": "919876543210",
                    "biz_opaque_callback_data": reply,
                    **more,
                }
            ]
        )

    return run


def test_refused(rules, customer, write, meta, replies, follow_ups):
    meta.fail(131026)
    write("price")
    assert len(meta.sent) == 1
    assert replies() == [("price", "failed", 131026)]
    assert follow_ups() == FAILED


@pytest.mark.parametrize("code", [130429, 131000])
def test_meta_is_busy(rules, customer, write, meta, replies, follow_ups, code):
    def better_after_two():
        if len(meta.sent) == 2:
            meta.answer()

    meta.fail(code)
    meta.while_answering = better_after_two
    write("price")
    assert len(meta.sent) == 3
    assert replies() == [("price", "accepted", None)]
    meta.while_answering = None
    meta.fail(code)
    write("price")
    assert len(meta.sent) == 6
    assert replies()[1] == ("price", "failed", code)
    assert follow_ups() == FAILED


def test_no_connection(rules, customer, write, settings, meta, replies, follow_ups, monkeypatch):
    monkeypatch.setattr(settings, "graph_api_address", "http://127.0.0.1:1")
    write("price")
    assert meta.sent == []
    assert replies() == [("price", "failed", None)]
    assert follow_ups() == FAILED


def test_an_unclear_answer_is_never_sent_again(rules, customer, write, meta, replies, follow_ups, status):
    meta.answer_raw("<html>", 502)
    write("price")
    assert len(meta.sent) == 1
    assert replies() == [("price", "unknown", None)]
    assert follow_ups() == []
    status("delivered")
    assert replies() == [("price", "accepted", None)]


def test_a_serious_error_pauses_everything(rules, customer, write, meta, replies, follow_ups, db):
    meta.fail(190)
    write("price")
    assert db.rows("select sending_paused, pause_reason from whatsapp_account") == [(True, "token_expired")]
    assert db.one("select alert_key from alerts") == "token_expired"
    db.rows("delete from follow_ups")
    meta.answer()
    assert write("price") == []  # paused
    assert replies()[1] == ("price", "failed", None)
    assert follow_ups() == FAILED


def test_a_stop_counts_while_everything_is_paused(rules, customer, write, meta, follow_ups, db):
    meta.fail(190)
    assert len(write("stop")) == 1
    assert follow_ups() == []
    assert db.one("select consent_status::text from contacts") == "opted_out"


def test_no_follow_up_for_a_stop_that_cannot_be_confirmed(rules, add_customer, write, meta, follow_ups):
    add_customer(phone="9876543210")
    add_customer(phone="9876543211")
    meta.fail(190)
    write("price")
    assert write("stop", phone="919876543211") == []  # paused
    assert follow_ups() == FAILED


def test_news_about_a_reply(rules, customer, write, status, replies, follow_ups, db):
    write("price")
    for value in ("sent", "delivered", "read"):
        status(value)
    assert replies() == [("price", "accepted", None)]
    assert db.one("select reply_wamid from inbound_messages") == "wamid.1"
    contact = UUID(customer)
    assert db.rows("select distinct contact_id from webhook_events") == [(contact,)]
    status("failed", errors=[{"code": 131042}])
    assert replies() == [("price", "failed", 131042)]
    assert follow_ups() == FAILED
    assert db.one("select pause_reason from whatsapp_account") == "payment_problem"
    status("failed", id="again", errors=[{"code": 131026}])
    assert replies() == [("price", "failed", 131042)]


def test_news_without_our_id(rules, customer, write, status, replies):
    write("price")
    status("failed", id="wamid.1", biz_opaque_callback_data=None, errors=[{"code": 131026}])
    assert replies() == [("price", "failed", 131026)]
    status("sent", id="wamid.1")  # late
    assert replies() == [("price", "failed", 131026)]


def test_news_before_the_answer(rules, customer, write, deliver, process, meta, replies, db):
    """Meta says "delivered" while we still wait for its answer."""

    def quick():
        meta.while_answering = None
        reply = db.one("select id::text from inbound_messages")
        item = {"id": "wamid.1", "status": "delivered", "timestamp": "1", "biz_opaque_callback_data": reply}
        deliver(statuses=[item])
        process(db.one("select max(id) from webhook_events"))
        assert replies() == [("price", "accepted", None)]
        meta.answer_raw("<html>", 502)

    meta.answer_raw("<html>", 502)
    meta.while_answering = quick
    write("price")
    assert replies() == [("price", "accepted", None)]


def erase(admin, customer):
    answer = admin.http.delete(f"/contacts/{customer}", headers={"X-CSRF-Token": admin.csrf})
    assert answer.status_code == 204, answer.text


def test_erased_while_sending(rules, customer, write, admin, meta, status, db):
    meta.while_answering = lambda: erase(admin, customer)
    write("price")
    meta.while_answering = None
    columns = "reply_status::text, reply_wamid, body, from_phone"
    row = [("accepted", None, None, None)]
    assert db.rows(f"select {columns} from inbound_messages") == row  # noqa: S608
    status("read")
    assert db.rows(f"select {columns} from inbound_messages") == row  # noqa: S608
    # Later news holds the phone number, so it is emptied at once.
    assert db.rows("select payload from webhook_events") == [({},)]


def test_a_reply_that_got_stuck(rules, customer, write, run_job, replies, db):
    write("price")
    write("offer")
    db.rows("update inbound_messages set reply_status = 'sending'")
    db.rows("update inbound_messages set created_at = now() - interval '6 minutes' where body = 'price'")
    assert mark_stuck_replies_job in dispatcher.JOBS
    run_job(mark_stuck_replies_job)
    assert sorted(replies()) == [("offer", "sending", None), ("price", "unknown", None)]


def test_nothing_is_sent_when_saving_fails(rules, customer, deliver, process, incoming, meta, monkeypatch):
    path = "modules.auto_replies.services.reply_to_customer_service.is_sending_paused"

    async def broken(*_):
        raise ConnectionError

    deliver(messages=[incoming("price")])
    with monkeypatch.context() as patch, pytest.raises(ConnectionError):
        patch.setattr(path, broken)
        process()
    assert meta.sent == []
    process()
    assert len(meta.sent) == 1


def test_all_programs_together(rules, customer, rabbit, deliver, incoming, meta, db, replies):
    # Two people, because several messages are handled side by side, in any order.
    messages = [incoming("price"), incoming("call me", phone="919876543211")]

    async def run():
        stop = asyncio.Event()
        programs = [
            asyncio.create_task(dispatcher.run(rabbit, stop)),
            asyncio.create_task(event_processor.run(rabbit, stop)),
        ]
        await asyncio.to_thread(deliver, messages=messages)
        until = time.monotonic() + 30
        query = "select count(*) from inbound_messages where reply_status = 'accepted'"
        while db.one(query) < 2 and time.monotonic() < until:  # noqa: ASYNC110
            await asyncio.sleep(0.2)
        stop.set()
        return await asyncio.gather(*programs)

    assert asyncio.run(run()) == [0, 0]
    assert sorted(message["text"]["body"] for message in meta.sent) == ["See the list", "We will call you"]
