"""Stop or resume inside WhatsApp. A resume does not restore consent, only an admin can do that."""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from modules.consent.services.record_whatsapp_opt_out_service import FROM_META
from modules.contacts.services.whatsapp_person_service import lock_person
from modules.webhooks.events.outcome import Outcome
from modules.webhooks.services.stop_person_service import stop_person
from shared.config.settings import Settings
from shared.whatsapp.payload_reader import read_preference


async def handle_preference(db: AsyncSession, settings: Settings, item: dict[str, Any]) -> Outcome:
    preference = read_preference(item)
    if preference is None:
        return Outcome()
    contact = await lock_person(db, preference.person)
    if preference.value == "stop":
        await stop_person(db, settings, contact, preference.person, FROM_META, preference.happened_at)
    return Outcome(contact_id=contact.id if contact else None)
