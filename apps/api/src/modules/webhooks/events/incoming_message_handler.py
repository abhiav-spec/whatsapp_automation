"""Customer replies. They are saved, and a STOP counts at once. Automatic answers come later."""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from modules.consent.services.record_whatsapp_opt_out_service import FROM_REPLY
from modules.contacts.services.whatsapp_person_service import lock_person
from modules.messages.services.message_facts_service import find_answered_message
from modules.webhooks.events.outcome import Outcome
from modules.webhooks.repositories.inbound_message_repository import add_inbound_message
from modules.webhooks.services.stop_person_service import stop_person
from modules.webhooks.utils.stop_word_util import is_stop
from shared.config.settings import Settings
from shared.whatsapp.payload_reader import read_incoming


async def handle_incoming(db: AsyncSession, settings: Settings, item: dict[str, Any]) -> Outcome:
    incoming = read_incoming(item)
    if incoming is None:
        return Outcome()
    answered = await find_answered_message(db, incoming.answers_wamid) if incoming.answers_wamid else None
    message_id, customer_id = answered or (None, None)
    contact = await lock_person(db, incoming.person, customer_id)
    await add_inbound_message(
        db,
        wamid=incoming.wamid,
        contact_id=contact.id if contact else None,
        from_phone=incoming.person.phone,
        from_user_id=incoming.person.user_id,
        reply_to_message=message_id,
        message_type=incoming.kind,
        body=incoming.text,
        button_payload=incoming.button_payload,
        received_at=incoming.sent_at,
    )
    if is_stop(incoming.text) or is_stop(incoming.button_payload):
        await stop_person(db, settings, contact, incoming.person, FROM_REPLY, incoming.sent_at)
    return Outcome(contact_id=contact.id if contact else None)
