"""One customer with tags and consent history."""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import Row
from sqlalchemy.ext.asyncio import AsyncSession

from modules.consent.services.list_consent_history_service import list_consent_history
from modules.contacts.repositories.contact_tags_repository import tags_of
from modules.contacts.repositories.get_contact_repository import find_contact
from modules.contacts.services.lock_contact_service import ContactNotFound
from shared.database.models.consent import ConsentEvent
from shared.database.models.contact import Contact, Tag


@dataclass(frozen=True)
class ContactDetails:
    contact: Contact
    tags: Sequence[Tag]
    history: Sequence[Row[tuple[ConsentEvent, str | None]]]


async def get_contact(db: AsyncSession, contact_id: UUID) -> ContactDetails:
    async with db.begin():
        contact = await find_contact(db, contact_id)
        if contact is None:
            raise ContactNotFound
        tags = (await tags_of(db, [contact.id]))[contact.id]
        return ContactDetails(contact, tags, await list_consent_history(db, contact.id))
