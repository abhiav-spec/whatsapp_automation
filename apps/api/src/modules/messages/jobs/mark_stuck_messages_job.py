"""Unclear results become unknown. A sender stopped before it could save the answer from Meta."""

import logging
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.messages.constants.message_constants import CHECK_EVERY, STUCK_AFTER
from modules.messages.repositories.message_repository import mark_stuck
from shared.utils.time_util import now

log = logging.getLogger("sender")


async def mark_stuck_messages_job(session_factory: async_sessionmaker[AsyncSession], *_) -> timedelta:
    async with session_factory() as db, db.begin():
        if count := await mark_stuck(db, now() - STUCK_AFTER):
            log.warning("%d messages have no clear result.", count)
    return CHECK_EVERY
