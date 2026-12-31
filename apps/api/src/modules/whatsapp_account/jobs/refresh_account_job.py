"""Read the limit from Meta every hour."""

import logging
from datetime import timedelta

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.whatsapp_account.constants.account_constants import CHECK_EVERY, RETRY_AFTER
from modules.whatsapp_account.services.refresh_account_service import refresh_account
from shared.whatsapp.client import WhatsAppClient

log = logging.getLogger("whatsapp")


async def refresh_account_job(
    session_factory: async_sessionmaker[AsyncSession], whatsapp: WhatsAppClient
) -> timedelta:
    """Run once. Return how long to wait before the next run."""
    try:
        async with session_factory() as db:
            worked = await refresh_account(db, whatsapp)
    except SQLAlchemyError as error:
        log.error("The account could not be saved: %s", type(error).__name__)
        worked = False
    return CHECK_EVERY if worked else RETRY_AFTER
