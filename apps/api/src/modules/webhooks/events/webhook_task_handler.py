"""Consumer: picks the right handler. Everything about one event is saved together."""

import logging

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.auto_replies.services.reply_to_customer_service import Reply
from modules.auto_replies.services.send_reply_service import send_reply
from modules.webhooks.events.incoming_message_handler import handle_incoming
from modules.webhooks.events.message_status_handler import handle_status
from modules.webhooks.events.user_preference_handler import handle_preference
from modules.webhooks.repositories.receive_webhook_repository import lock_event, save_fault
from shared.config.settings import Settings
from shared.utils.time_util import now
from shared.whatsapp.client import WhatsAppClient

log = logging.getLogger("events")

HANDLERS = {"messages": handle_incoming, "statuses": handle_status, "user_preferences": handle_preference}


def webhook_task_handler(
    session_factory: async_sessionmaker[AsyncSession], whatsapp: WhatsAppClient, settings: Settings
):
    async def handle(task: str) -> None:
        if not task.isdecimal():
            log.error("A task without an event ID was dropped.")
            return
        try:
            async with session_factory() as db, db.begin():
                reply = await _process(db, settings, int(task))
        except Exception as error:
            async with session_factory() as db, db.begin():
                await save_fault(db, int(task), type(error).__name__)
            raise
        if reply:
            await send_reply(session_factory, whatsapp, reply)

    return handle


async def _process(db: AsyncSession, settings: Settings, event_id: int) -> Reply | None:
    event = await lock_event(db, event_id)
    if event is None or event.processed_at is not None:
        return None  # RabbitMQ delivered it twice
    outcome = await HANDLERS[event.field](db, settings, event.payload)
    event.processed_at, event.contact_id = now(), outcome.contact_id
    if outcome.was_erased:
        event.payload = {}
    return outcome.reply
