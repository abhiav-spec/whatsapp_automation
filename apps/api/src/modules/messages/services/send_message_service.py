"""Check the rules, then send once.

The message is saved as "sending" before Meta is asked. If the program stops after that, the message
is never sent again, because nobody knows if Meta received it.
"""

import logging
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.messages.services.check_message_service import prepare_message
from modules.messages.services.save_result_service import save_accepted, save_refused, save_unclear
from shared.config.settings import Settings
from shared.whatsapp.client import NoAnswer, NotSent, Refused, WhatsAppClient

log = logging.getLogger("sender")


async def send_message(
    session_factory: async_sessionmaker[AsyncSession],
    whatsapp: WhatsAppClient,
    settings: Settings,
    message_id: UUID,
) -> None:
    async with session_factory() as db, db.begin():
        ready = await prepare_message(db, settings, message_id)
    if ready is None:
        return
    try:
        wamid = await whatsapp.send(ready.payload)
    except Refused as error:
        log.warning("Message %s was refused: %s", message_id, error)
        async with session_factory() as db, db.begin():
            await save_refused(db, whatsapp.phone_number_id, message_id, error.code)
    except NoAnswer as error:
        log.warning("Message %s has no clear result: %s", message_id, error)
        async with session_factory() as db, db.begin():
            await save_unclear(db, message_id, was_sent_perhaps=not isinstance(error, NotSent))
    else:
        async with session_factory() as db, db.begin():
            await save_accepted(db, message_id, wamid)
