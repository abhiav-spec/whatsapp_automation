"""Reload every day."""

import logging
from datetime import timedelta

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.templates.constants.template_constants import RETRY_AFTER, SYNC_EVERY
from modules.templates.services.sync_templates_service import save_templates
from shared.whatsapp.client import WhatsAppClient, WhatsAppError

log = logging.getLogger("whatsapp")


async def sync_templates_job(
    session_factory: async_sessionmaker[AsyncSession], whatsapp: WhatsAppClient
) -> timedelta:
    """Run once. Return how long to wait before the next run."""
    try:
        templates = await whatsapp.get_templates()
        async with session_factory() as db, db.begin():
            result = await save_templates(db, templates)
    except WhatsAppError as error:
        log.warning("The templates could not be loaded: %s", error)
        return RETRY_AFTER
    except SQLAlchemyError as error:
        log.error("The templates could not be saved: %s", type(error).__name__)
        return RETRY_AFTER
    log.info("Templates loaded: %s", result)
    return SYNC_EVERY
