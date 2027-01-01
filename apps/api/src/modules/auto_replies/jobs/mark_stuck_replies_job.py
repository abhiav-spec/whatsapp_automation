"""The program stopped while it was sending a reply. Nobody knows if Meta got it, so it is not sent again."""

import logging
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.auto_replies.constants.auto_reply_constants import CHECK_EVERY, STUCK_AFTER
from modules.auto_replies.repositories.replies_repository import mark_stuck
from shared.utils.time_util import now

log = logging.getLogger("events")


async def mark_stuck_replies_job(session_factory: async_sessionmaker[AsyncSession], *_) -> timedelta:
    async with session_factory() as db, db.begin():
        if count := await mark_stuck(db, now() - STUCK_AFTER):
            log.warning("%d automatic replies have no clear result.", count)
    return CHECK_EVERY
