"""For webhooks and automatic replies: who is this? The caller opens the transaction."""

from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.contacts.repositories.create_contact_repository import add_contact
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


async def suppress_unknown_person(db: AsyncSession, person: Person, hash_secret: str) -> bool | None:
    """If this number is added as a customer later, it starts as opted out. Only the hash is saved.

    Return whether this is new, or None if the number is not known.
    """
    phone = _phone(person)
    return await add_suppressed_phone(db, hash_phone(phone, hash_secret)) if phone else None


async def add_person(db: AsyncSession, person: Person, hash_secret: str) -> Contact | None:
    """Somebody who is not in our list asked for a call. None if the number is not known.

    There is no consent, and after an earlier STOP the new customer starts as opted out.
    """
    phone = _phone(person)
    if phone is None:
        return None
    contact = Contact(phone=phone, phone_hash=hash_phone(phone, hash_secret))
    await add_contact(db, contact)  # if somebody adds the same number now, this event is tried again
    await remember_user_id(db, contact, person.user_id)
    write_audit_log(
        db,
        AuditAction.CONTACT_CREATED,
        user_id=None,
        record_type="contact",
        record_id=contact.id,
        details={"source": "whatsapp"},
    )
    return contact


def mark_interested(contact: Contact, when: datetime) -> None:
    contact.last_interested_at = max(contact.last_interested_at or when, when)


def _phone(person: Person) -> str | None:
    return clean_phone(person.phone) if person.phone else None
