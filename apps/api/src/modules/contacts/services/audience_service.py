"""For the campaigns module: the customers with these tags. The caller opens the transaction."""

from collections.abc import Collection, Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.contacts.repositories.audience_repository import Person, find_audience
from modules.contacts.repositories.get_contact_repository import find_contact, find_contact_id_by_phone
from shared.database.models.contact import Contact


async def list_audience(
    db: AsyncSession, tag_ids: Collection[UUID] | None, *, needs_all_tags: bool, lock_granted: bool = False
) -> Sequence[Person]:
    """tag_ids None means every customer. With lock_granted, only customers with consent come back."""
    return await find_audience(db, tag_ids, needs_all_tags, lock_granted)


async def lock_by_phone(db: AsyncSession, phone: str) -> Contact | None:
    contact_id = await find_contact_id_by_phone(db, phone)
    return await find_contact(db, contact_id, lock=True) if contact_id else None


async def lock_for_message(db: AsyncSession, contact_id: UUID) -> Contact | None:
    """None if the customer was erased. Until the transaction ends, nobody can say STOP."""
    return await find_contact(db, contact_id, lock=True)
