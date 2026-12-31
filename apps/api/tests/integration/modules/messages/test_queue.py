"""The dispatcher's choice of messages, RabbitMQ and both programs together."""

import asyncio
import logging
import time

import pytest
from factories import BODY
from fake_meta.server import template

from modules.messages.constants import message_constants
from modules.messages.jobs import publish_messages_job as publish_file
from modules.messages.jobs.publish_messages_job import publish_messages_job
from modules.messages.jobs.report_failed_tasks_job import report_failed_tasks_job
from shared.database.engine import create_engine
from shared.database.session import create_session_factory
from shared.queue import consumer
from shared.queue.connection import QueueDown, TaskQueue
from shared.queue.topology import FAILED, SEND
from workers import dispatcher, sender


def limit(db, settings, number):
    query = (
        "insert into whatsapp_account (phone_number_id, daily_limit) values (%s, %s)"
        " on conflict (phone_number_id) do update set daily_limit = excluded.daily_limit"
    )
    db.rows(query, settings.whatsapp_phone_number_id, number)


def test_five_at_a_time_and_each_once(ready, publish, db):
    ready(7)
    first, second = publish(), publish()
    assert (len(first), len(second), len(set(first + second))) == (5, 2, 7)
    assert publish() == []
    assert db.one("select count(*) from messages where published_at is null") == 0


def test_a_lost_task_is_given_out_again(ready, publish, db):
    ready()
    [message] = publish()
    db.rows("update messages set published_at = now() - interval '9 minutes'")
    assert publish() == []
    db.rows("update messages set published_at = now() - interval '11 minutes'")
    assert publish() == [message]


def test_only_campaigns_that_are_sending(ready, act, publish, db):
    campaign = ready()
    for status in ("scheduled", "paused", "pending_approval"):
        db.rows("update campaigns set status = %s, scheduled_at = now()", status)
        assert publish() == []
    db.rows("update campaigns set status = 'sending'")
    db.rows("update messages set next_attempt_at = now() + interval '1 minute'")
    assert publish() == []
    assert campaign


def test_tests_go_first(staff, ready, add_campaign, add_customer, publish, db):
    ready(6)
    add_customer(phone="9876543210")
    staff.post(f"/campaigns/{add_campaign()}/test", {"phone": "9876543210"})
    test = db.one("select id from messages where is_test")
    assert publish()[0] == test


def test_the_daily_limit(ready, settings, publish, send, add_campaign, act, db):
    limit(db, settings, 2)
    ready(3)
    given = publish()
    assert len(given) == 2
    assert publish() == []  # those on their way count too
    send(*given)
    assert publish() == []
    # A second campaign can reach the same two customers, because Meta counts customers.
    act(add_campaign(), "confirm")
    again = publish()
    query = "select count(distinct contact_id), count(*) from messages where id = any(%s)"
    assert db.rows(query, given + again) == [(2, 4)]
    send(*again)
    limit(db, settings, 3)
    last = publish()  # both messages of the third customer
    assert db.rows(query, given + again + last) == [(3, 6)]


def test_the_daily_limit_opens_again_after_24_hours(ready, settings, publish, send, db):
    limit(db, settings, 1)
    ready(2)
    [first] = publish()
    send(first)
    db.rows(
        "update messages set send_started_at = now() - interval '23 hours 59 minutes' where id = %s", first
    )
    assert publish() == []
    db.rows("update messages set send_started_at = now() - interval '24 hours 1 minute' where id = %s", first)
    assert len(publish()) == 1


def test_no_daily_limit(ready, settings, publish, db):
    limit(db, settings, 1)
    db.rows("update whatsapp_account set is_unlimited = true")
    ready(3)
    assert len(publish()) == 3


def test_when_rabbitmq_is_down_nothing_is_lost(ready, settings, db):
    ready()

    async def run():
        engine = create_engine(settings.sqlalchemy_url)
        tasks = TaskQueue("amqp://secret-user:secret-pass@127.0.0.1:1/")
        try:
            with pytest.raises(QueueDown) as error:
                await publish_messages_job(
                    create_session_factory(engine), tasks, settings.whatsapp_phone_number_id
                )
            return error.value
        finally:
            await engine.dispose()

    error = asyncio.run(run())
    assert "secret" not in str(error) and error.__cause__ is None
    assert db.rows("select status, published_at from messages") == [("queued", None)]


def run_consumer(url, handler, until, **changes):
    """Consume until the condition is true."""

    async def run():
        stop, tasks = asyncio.Event(), TaskQueue(url)
        work = asyncio.create_task(consumer.consume(tasks, SEND, lambda task: handler(task, tasks), stop, 5))
        try:
            async with asyncio.timeout(20):
                while not until():  # noqa: ASYNC110
                    await asyncio.sleep(0.02)
        finally:
            stop.set()
            await work
            await tasks.close()

    asyncio.run(run())


def put(url, *texts):
    async def run():
        tasks = TaskQueue(url)
        for text in texts:
            await tasks.publish(SEND, text)
        await tasks.close()

    asyncio.run(run())


def count(url, queue) -> int:
    async def run():
        tasks = TaskQueue(url)
        async with tasks.channel() as channel:
            found = await channel.declare_queue(queue, passive=True)
        await tasks.close()
        return found.declaration_result.message_count

    return asyncio.run(run())


def test_a_task_that_always_fails_ends_in_the_failed_queue(rabbit, rabbitmq_url, db, monkeypatch, caplog):
    monkeypatch.setattr(consumer, "PAUSE_AFTER_A_FAULT", 0)
    tries = []

    async def handler(task, _):
        tries.append(task)
        if task == "bad":
            raise ValueError("a private detail")

    put(rabbitmq_url, "bad", "good")
    run_consumer(rabbitmq_url, handler, lambda: tries.count("bad") == 6)
    assert tries.count("good") == 1
    stop_at = time.monotonic() + 10
    while count(rabbitmq_url, FAILED) != 1:
        assert time.monotonic() < stop_at
        time.sleep(0.05)
    assert "A task failed: ValueError" in caplog.text and "private" not in caplog.text

    async def report():
        engine, tasks = create_engine(rabbit.sqlalchemy_url), TaskQueue(rabbitmq_url)
        await report_failed_tasks_job(create_session_factory(engine), tasks)
        await tasks.close()
        await engine.dispose()

    asyncio.run(report())
    assert db.one("select alert_key from alerts") == "failed_tasks"
    assert count(rabbitmq_url, FAILED) == 0


def test_an_unfinished_task_comes_back_after_a_lost_connection(rabbit, rabbitmq_url, monkeypatch):
    monkeypatch.setattr(consumer, "RECONNECT_AFTER", 0)
    done, tries = [], []

    async def handler(task, tasks):
        tries.append(task)
        if len(tries) == 1:
            await tasks._connection.close()
            await asyncio.sleep(0.1)
            return  # it was handled, but RabbitMQ never heard that
        done.append(task)

    put(rabbitmq_url, "a")
    run_consumer(rabbitmq_url, handler, lambda: bool(done))
    assert (tries, done) == (["a", "a"], ["a"])


def test_a_started_task_is_finished_before_the_program_ends(rabbit, rabbitmq_url):
    started, finished = [], []

    async def handler(task, _):
        started.append(task)
        await asyncio.sleep(0.5)
        finished.append(task)

    put(rabbitmq_url, "a", "b")
    run_consumer(rabbitmq_url, handler, lambda: len(started) == 2)
    assert sorted(finished) == ["a", "b"]
    assert count(rabbitmq_url, SEND) == 0


def test_both_programs_send_a_whole_campaign(staff, rabbit, ready, meta, db, monkeypatch, rabbitmq_url):
    monkeypatch.setattr(publish_file, "PER_SECOND", 100)
    monkeypatch.setattr(publish_file, "PUBLISH_EVERY", message_constants.PUBLISH_EVERY / 20)
    campaign = ready(30)
    meta.pages = [[template("offer", BODY)]]  # the dispatcher also copies the templates
    put(rabbitmq_url, "not an ID")

    async def run():
        stop = asyncio.Event()
        programs = [
            asyncio.create_task(program.run(rabbit, stop)) for program in (dispatcher, sender, sender)
        ]
        query = "select count(*) from messages where status <> 'accepted'"
        async with asyncio.timeout(30):
            while await asyncio.to_thread(db.one, query):  # noqa: ASYNC110
                await asyncio.sleep(0.05)
        stop.set()
        return await asyncio.gather(*programs)

    assert asyncio.run(run()) == [0, 0, 0]
    assert len({message["to"] for message in meta.sent}) == len(meta.sent) == 30
    assert staff.get(f"/campaigns/{campaign}").json()["messages"] == {"accepted": 30}


def test_programs_without_settings(settings, new_settings, caplog, monkeypatch):
    caplog.set_level(logging.INFO)
    assert asyncio.run(sender.run(new_settings(), asyncio.Event())) == 1
    assert "RABBITMQ_URL" in caplog.text
    stop = asyncio.Event()

    async def job(*_):
        stop.set()
        return message_constants.CHECK_EVERY

    monkeypatch.setattr(dispatcher, "JOBS", (job,))
    assert asyncio.run(dispatcher.run(settings, stop)) == 0  # without RabbitMQ the other jobs still run
    assert "Nothing will be sent" in caplog.text


def test_the_dispatcher_waits_for_rabbitmq(monkeypatch, caplog):
    monkeypatch.setattr(dispatcher, "QUEUE_DOWN_WAIT", message_constants.CHECK_EVERY * 0)
    stop, runs = asyncio.Event(), []

    async def job():
        runs.append(1)
        if len(runs) == 3:
            stop.set()
        raise QueueDown("ConnectionError")

    asyncio.run(dispatcher.repeat(job, stop))
    assert len(runs) == 3 and "RabbitMQ cannot be used" in caplog.text
