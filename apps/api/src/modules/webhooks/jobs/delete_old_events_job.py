"""Remove raw events, and messages of people who are not customers, after 30 days."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.webhooks.constants.webhook_constants import DELETE_EVERY, KEEP_FOR
from modules.webhooks.repositories.inbound_message_repository import delete_messages_of_strangers
from modules.webhooks.repositories.receive_webhook_repository import delete_events
from shared.utils.time_util import now


async def delete_old_events_job(session_factory: async_sessionmaker[AsyncSession], *_) -> timedelta:
    async with session_factory() as db, db.begin():
        await delete_events(db, now() - KEEP_FOR)
        await delete_messages_of_strangers(db, now() - KEEP_FOR)
    return DELETE_EVERY
