"""Consumer: handles one send task."""

import logging
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.messages.services.send_message_service import send_message
from shared.config.settings import Settings
from shared.whatsapp.client import WhatsAppClient

log = logging.getLogger("sender")


def message_task_handler(
    session_factory: async_sessionmaker[AsyncSession], whatsapp: WhatsAppClient, settings: Settings
):
    async def handle(task: str) -> None:
        try:
            message_id = UUID(task)
        except ValueError:
            log.error("A task without a message ID was dropped.")
            return
        await send_message(session_factory, whatsapp, settings, message_id)

    return handle
