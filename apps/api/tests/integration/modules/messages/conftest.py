"""Run one part of the sending, with the real database, a real RabbitMQ and the pretend Meta."""

import asyncio
from contextlib import asynccontextmanager
from uuid import UUID

import pytest

from modules.messages.jobs.publish_messages_job import publish_messages_job
from modules.messages.services.send_message_service import send_message
from shared.database.engine import create_engine
from shared.database.session import create_session_factory
from shared.queue.topology import SEND
from shared.whatsapp.client import create_whatsapp_client


@asynccontextmanager
async def tools(settings):
    engine, whatsapp = create_engine(settings.sqlalchemy_url), create_whatsapp_client(settings)
    try:
        yield create_session_factory(engine), whatsapp
    finally:
        await whatsapp.close()
        await engine.dispose()


@pytest.fixture
def send(settings, db):
    """Handle the send task of one message, or of several at the same time."""

    def run(*message_ids, settings=settings) -> None:
        async def all_at_once():
            async with tools(settings) as (factory, whatsapp):
                await asyncio.gather(*(send_message(factory, whatsapp, settings, id_) for id_ in message_ids))

        asyncio.run(all_at_once())

    return run


@pytest.fixture
def send_waiting(send, db):
    """Every message that may be tried now."""

    def run() -> None:
        query = (
            "select id from messages where status = 'queued' and next_attempt_at <= now() order by created_at"
        )
        send(*(row[0] for row in db.rows(query)))

    return run


class PretendQueue:
    def __init__(self) -> None:
        self.given: list[UUID] = []

    async def publish(self, queue: str, task: str) -> None:
        assert queue == SEND
        self.given.append(UUID(task))


@pytest.fixture
def publish(settings):
    """Run the dispatcher's job once. Return the messages that it gave out."""

    def run() -> list[UUID]:
        async def once():
            tasks = PretendQueue()
            async with tools(settings) as (factory, _):
                await publish_messages_job(factory, tasks, settings.whatsapp_phone_number_id)
            return tasks.given

        return asyncio.run(once())

    return run
