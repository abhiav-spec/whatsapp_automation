"""Remove raw events after 30 days."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.webhooks.constants.webhook_constants import DELETE_EVERY, KEEP_FOR
from modules.webhooks.repositories.receive_webhook_repository import delete_events
from shared.utils.time_util import now


async def delete_old_events_job(session_factory: async_sessionmaker[AsyncSession], *_) -> timedelta:
    async with session_factory() as db, db.begin():
        await delete_events(db, now() - KEEP_FOR)
    return DELETE_EVERY
