"""Producer: queued rows to RabbitMQ, at the allowed speed and within the daily limit."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.messages.constants.message_constants import (
    PER_SECOND,
    PUBLISH_AGAIN_AFTER,
    PUBLISH_EVERY,
    TEST_VALID_FOR,
)
from modules.messages.repositories.message_repository import lock_ready_messages, skip_old_tests
from modules.messages.services.daily_limit_service import within_daily_limit
from modules.whatsapp_account.services.get_daily_limit_service import get_daily_limit, is_sending_paused
from shared.queue.connection import TaskQueue
from shared.queue.topology import SEND
from shared.utils.time_util import now


async def publish_messages_job(
    session_factory: async_sessionmaker[AsyncSession], tasks: TaskQueue, phone_number_id: str
) -> timedelta:
    async with session_factory() as db, db.begin():
        moment = now()
        await skip_old_tests(db, moment - TEST_VALID_FOR)
        if await is_sending_paused(db, phone_number_id):
            return PUBLISH_EVERY
        ready = await lock_ready_messages(db, moment, moment - PUBLISH_AGAIN_AFTER, PER_SECOND)
        if ready:
            limit = await get_daily_limit(db, phone_number_id)
            for message in await within_daily_limit(db, ready, limit, moment):
                # If saving fails after this, the task is given out twice. The sender notices that.
                await tasks.publish(SEND, str(message.id))
                message.published_at = moment
    return PUBLISH_EVERY
