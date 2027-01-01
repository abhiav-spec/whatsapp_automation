"""Producer: saved events to RabbitMQ."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.webhooks.constants.webhook_constants import (
    PUBLISH_AGAIN_AFTER,
    PUBLISH_AT_ONCE,
    PUBLISH_EVERY,
)
from modules.webhooks.repositories.receive_webhook_repository import lock_waiting_events
from shared.queue.connection import TaskQueue
from shared.queue.topology import EVENTS
from shared.utils.time_util import now


async def publish_events_job(
    session_factory: async_sessionmaker[AsyncSession], tasks: TaskQueue, *_
) -> timedelta:
    async with session_factory() as db, db.begin():
        events = await lock_waiting_events(db, now() - PUBLISH_AGAIN_AFTER, PUBLISH_AT_ONCE)
        for event in events:
            await tasks.publish(EVENTS, str(event.id))
            event.published_at = now()
    return timedelta(0) if len(events) == PUBLISH_AT_ONCE else PUBLISH_EVERY
