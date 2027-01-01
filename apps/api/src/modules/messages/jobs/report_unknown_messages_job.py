"""Tell the admin about messages that still have no clear result after 24 hours."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.alerts.services.raise_alert_service import raise_alert
from modules.messages.repositories.message_repository import count_unknown
from shared.utils.time_util import now

CHECK_EVERY = timedelta(hours=1)
ALERT = "Some messages have had no clear result from Meta for 24 hours. They are not sent again."


async def report_unknown_messages_job(session_factory: async_sessionmaker[AsyncSession], *_) -> timedelta:
    day_ago = now() - timedelta(hours=24)
    async with session_factory() as db, db.begin():
        # Only those of the last hour, or an alert that an admin has closed would open again at once.
        if count := await count_unknown(db, day_ago - CHECK_EVERY, day_ago):
            await raise_alert(db, "unknown_messages", ALERT, {"messages": count})
    return CHECK_EVERY
