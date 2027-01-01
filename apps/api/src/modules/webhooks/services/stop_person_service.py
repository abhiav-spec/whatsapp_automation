"""Save a STOP, also from somebody who is not in our list. The caller opens the transaction."""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from modules.alerts.services.raise_alert_service import raise_alert
from modules.consent.services.record_whatsapp_opt_out_service import record_whatsapp_opt_out
from modules.contacts.services.whatsapp_person_service import suppress_unknown_person
from shared.config.settings import Settings
from shared.database.models.contact import Contact
from shared.whatsapp.payload_reader import Person

ALERT = "Somebody who is not in the customer list wrote STOP, and the phone number is not known."


async def stop_person(
    db: AsyncSession,
    settings: Settings,
    contact: Contact | None,
    person: Person,
    source: str,
    stopped_at: datetime,
) -> None:
    if contact:
        await record_whatsapp_opt_out(db, contact, source, stopped_at)
    elif not await suppress_unknown_person(db, person, settings.phone_hash_secret.get_secret_value()):
        await raise_alert(db, "stop_from_unknown_person", ALERT)
