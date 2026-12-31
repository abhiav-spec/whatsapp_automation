"""Tell the admin about tasks that failed 5 times. The messages themselves are still in PostgreSQL."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.alerts.services.raise_alert_service import raise_alert
from modules.messages.constants.message_constants import CHECK_EVERY
from shared.queue.connection import TaskQueue
from shared.queue.topology import FAILED

ALERT = "Some messages failed 5 times because of a fault in our software. They are tried again later."


async def report_failed_tasks_job(
    session_factory: async_sessionmaker[AsyncSession], tasks: TaskQueue, *_
) -> timedelta:
    async with tasks.channel() as channel:
        queue = await channel.get_queue(FAILED, ensure=False)
        found = []
        while len(found) < 1000 and (task := await queue.get(fail=False)):
            found.append(task)
        if found:
            async with session_factory() as db, db.begin():
                await raise_alert(db, "failed_tasks", ALERT)
            for task in found:
                await task.ack()
    return CHECK_EVERY
