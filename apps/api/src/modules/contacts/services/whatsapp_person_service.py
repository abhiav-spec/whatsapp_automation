"""For the webhooks module: who is this? The caller opens the transaction."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.contacts.repositories.get_contact_repository import find_contact, find_contact_id_by_phone
from modules.contacts.repositories.whatsapp_person_repository import (
    add_suppressed_phone,
    find_contact_id_by_user_id,
)
from modules.contacts.utils.phone_hash_util import hash_phone
from shared.database.models.contact import Contact
from shared.utils.phone_util import clean_phone
from shared.whatsapp.payload_reader import Person


async def lock_person(db: AsyncSession, person: Person, known_contact: UUID | None = None) -> Contact | None:
    """By Meta's user ID, then by phone number, then by the message that the person answered."""
    contact_id = await find_contact_id_by_user_id(db, person.user_id) if person.user_id else None
    if contact_id is None and (phone := _phone(person)):
        contact_id = await find_contact_id_by_phone(db, phone)
    contact_id = contact_id or known_contact
    contact = await find_contact(db, contact_id, lock=True) if contact_id else None
    if contact:
        await remember_user_id(db, contact, person.user_id)
    return contact


async def remember_user_id(db: AsyncSession, contact: Contact, user_id: str | None) -> None:
    """Later this customer may write without a phone number. The ID changes with a new number."""
    if user_id and contact.whatsapp_user_id != user_id and not await find_contact_id_by_user_id(db, user_id):
        contact.whatsapp_user_id = user_id
        await db.flush()


async def suppress_unknown_person(db: AsyncSession, person: Person, hash_secret: str) -> bool:
    """If this number is added as a customer later, it starts as opted out. Only the hash is saved."""
    phone = _phone(person)
    if phone is None:
        return False
    await add_suppressed_phone(db, hash_phone(phone, hash_secret))
    return True


def _phone(person: Person) -> str | None:
    return clean_phone(person.phone) if person.phone else None
