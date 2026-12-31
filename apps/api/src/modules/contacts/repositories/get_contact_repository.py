"""Find one customer. Erased customers are never found."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.contact import Contact


async def find_contact(db: AsyncSession, contact_id: UUID, *, lock: bool = False) -> Contact | None:
    query = select(Contact).where(Contact.id == contact_id, Contact.erased_at.is_(None))
    return await db.scalar(query.with_for_update() if lock else query)


async def find_contact_id_by_phone(db: AsyncSession, phone: str) -> UUID | None:
    return await db.scalar(select(Contact.id).where(Contact.phone == phone, Contact.erased_at.is_(None)))
