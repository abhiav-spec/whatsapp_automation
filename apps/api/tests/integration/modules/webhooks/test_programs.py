"""The queue, faults, old events, alerts and all programs together."""

import asyncio
import logging
from datetime import timedelta

import pytest
from factories import BODY
from fake_meta.server import template

from modules.messages.jobs.report_unknown_messages_job import report_unknown_messages_job
from modules.webhooks.events import webhook_task_handler
from modules.webhooks.events.outcome import Outcome
from modules.webhooks.jobs import publish_events_job as publish_file
from modules.webhooks.jobs.delete_old_events_job import delete_old_events_job
from modules.webhooks.jobs.publish_events_job import publish_events_job
from modules.webhooks.jobs.report_silence_job import report_silence_job
from shared.database.engine import create_engine
from shared.database.session import create_session_factory
from shared.queue.topology import EVENTS
from workers import dispatcher, event_processor, sender

STATUS = {"id": "wamid.1", "status": "sent", "timestamp": "1767225600"}


class PretendQueue:
    def __init__(self) -> None:
        self.given = []

    async def publish(self, queue: str, task: str) -> None:
        assert queue == EVENTS
        self.given.append(int(task))


@pytest.fixture
def publish(app, db):
    def run() -> tuple[list[int], timedelta]:
        async def once():
            engine, tasks = create_engine(app.state.settings.sqlalchemy_url), PretendQueue()
            wait = await publish_events_job(create_session_factory(engine), tasks, "1")
            await engine.dispose()
            return tasks.given, wait

        return asyncio.run(once())

    return run


def test_events_are_given_out_once_and_in_order(deliver, publish, process, db, monkeypatch):
    monkeypatch.setattr(publish_file, "PUBLISH_AT_ONCE", 2)
    deliver(statuses=[{**STATUS, "id": str(number)} for number in range(3)])
    ids = [row[0] for row in db.rows("select id from webhook_events order by id")]
    assert publish() == (ids[:2], timedelta(0))
    assert publish() == (ids[2:], timedelta(seconds=1))
    assert publish()[0] == []
    db.rows("update webhook_events set published_at = now() - interval '11 minutes'")
    process(ids[0])
    assert publish()[0] == ids[1:]


def test_an_event_with_a_fault(deliver, process, publish, db, monkeypatch, caplog):
    async def broken(*_):
        raise ValueError("919876543210")

    deliver(messages=[{"id": "w"}])
    with monkeypatch.context() as patch, pytest.raises(ValueError):
        patch.setitem(webhook_task_handler.HANDLERS, "messages", broken)
        process()
    row = db.rows("select attempts, last_error, processed_at from webhook_events")
    assert row == [(1, "ValueError", None)]
    db.rows("update webhook_events set attempts = 30")
    assert publish()[0] == []
    db.rows("update webhook_events set attempts = 29")
    assert len(publish()[0]) == 1
    process()
    assert db.one("select processed_at is not null from webhook_events")


def test_a_fault_in_the_middle_saves_nothing(sent, deliver, process, db, monkeypatch):
    sent()
    deliver(messages=[{"id": "w", "from": "919876543210", "type": "text", "text": {"body": "STOP"}}])
    path = "modules.webhooks.services.stop_person_service.record_whatsapp_opt_out"

    async def broken(*_):
        raise ConnectionError

    with monkeypatch.context() as patch, pytest.raises(ConnectionError):
        patch.setattr(path, broken)
        process()
    assert db.one("select count(*) from inbound_messages") == 0
    process()
    assert db.one("select count(*) from inbound_messages") == 1
    assert db.one("select consent_status from contacts") == "opted_out"


def test_an_old_stop_that_comes_twice_does_not_undo_the_admin(sent, news, process, admin, db):
    sent()
    news(messages=[{"id": "w", "from": "919876543210", "type": "text", "text": {"body": "STOP"}}])
    contact = db.one("select id from contacts")
    details = {"source": "phone_call", "proof_note": "The customer called and wants offers again"}
    answer = admin.post(f"/contacts/{contact}/reverse-opt-out", details)
    assert answer.status_code == 200, answer.text
    process(db.one("select id from webhook_events"))
    assert db.one("select consent_status from contacts") == "granted"


def test_one_event_in_two_programs_is_handled_once(deliver, process, db, monkeypatch):
    handled = []

    async def slow(*_):
        handled.append(1)
        await asyncio.sleep(0.2)
        return Outcome()

    monkeypatch.setitem(webhook_task_handler.HANDLERS, "messages", slow)
    deliver(messages=[{"id": "w"}])
    event = db.one("select id from webhook_events")
    process(event, event, event, at_once=True)
    assert handled == [1]


def test_a_task_that_is_no_event(process, caplog):
    process("x", 999999)
    assert "without an event ID" in caplog.text


def test_old_events_are_deleted(deliver, run_job, db):
    deliver(statuses=[STATUS, {**STATUS, "status": "read"}])
    first = db.one("select min(id) from webhook_events")
    db.rows("update webhook_events set received_at = now() - interval '31 days' where id = %s", first)
    db.rows("update webhook_events set received_at = now() - interval '29 days' where id <> %s", first)
    run_job(delete_old_events_job)
    assert db.one("select count(*) from webhook_events") == 1


def test_an_alert_when_meta_is_silent(sent, deliver, run_job, db):
    sent()
    run_job(report_silence_job)
    assert db.one("select count(*) from alerts") == 0  # accepted just now
    db.rows("update messages set accepted_at = now() - interval '31 minutes'")
    deliver(statuses=[STATUS])
    run_job(report_silence_job)
    assert db.one("select count(*) from alerts") == 0  # other news came
    db.rows("update webhook_events set received_at = now() - interval '31 minutes'")
    run_job(report_silence_job)
    run_job(report_silence_job)
    assert db.rows("select alert_key from alerts") == [("webhook_silent",)]


def test_an_alert_for_messages_that_stay_unclear(sent, run_job, db):
    sent(status="unknown")
    for hours, alerts in ((23, 0), (26, 0), (24.5, 1)):
        db.rows("update messages set send_started_at = now() - %s", timedelta(hours=hours))
        run_job(report_unknown_messages_job)
        assert db.one("select count(*) from alerts") == alerts
    assert db.rows("select alert_key, details from alerts") == [("unknown_messages", {"messages": 1})]


def test_nothing_private_in_the_log(sent, news, caplog):
    caplog.set_level(logging.DEBUG)
    sent()
    news(messages=[{"id": "w", "from": "919876543210", "type": "text", "text": {"body": "My secret"}}])
    assert "9876543210" not in caplog.text and "My secret" not in caplog.text


def test_all_programs_together(staff, rabbit, ready, deliver, meta, db):
    """Campaign, sending, statuses and a STOP, with a real RabbitMQ."""
    campaign = ready(4)
    meta.pages = [[template("offer", BODY)]]

    async def until(query, count):
        async with asyncio.timeout(20):
            while await asyncio.to_thread(db.one, query) != count:  # noqa: ASYNC110
                await asyncio.sleep(0.05)

    async def run():
        stop = asyncio.Event()
        programs = [
            asyncio.create_task(program.run(rabbit, stop))
            for program in (dispatcher, sender, event_processor, event_processor)
        ]
        await until("select count(*) from messages where status = 'accepted'", 4)
        query = "select m.id::text, wamid, phone from messages m join contacts c on c.id = contact_id"
        rows = await asyncio.to_thread(db.rows, query)
        statuses = [
            {"id": wamid, "status": name, "timestamp": "1767225600", "biz_opaque_callback_data": own}
            for own, wamid, _ in rows
            for name in ("read", "sent", "delivered")
        ]
        reply = {"id": "w", "from": rows[0][2], "type": "text", "text": {"body": "STOP"}}
        await asyncio.to_thread(deliver, statuses=statuses, messages=[reply])
        await until("select count(*) from webhook_events where processed_at is not null", 13)
        stop.set()
        return await asyncio.gather(*programs)

    assert asyncio.run(run()) == [0, 0, 0, 0]
    assert staff.get(f"/campaigns/{campaign}").json()["messages"] == {"read": 4}
    assert db.one("select count(*) from contacts where consent_status = 'opted_out'") == 1


def test_the_program_without_settings(new_settings, caplog):
    assert asyncio.run(event_processor.run(new_settings(), asyncio.Event())) == 1
    assert "RABBITMQ_URL" in caplog.text
