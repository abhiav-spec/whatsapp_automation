"""Find a customer by what Meta tells us, and remember a STOP of somebody we do not know."""

from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.contact import Contact


async def find_contact_id_by_user_id(db: AsyncSession, user_id: str) -> UUID | None:
    return await db.scalar(select(Contact.id).where(Contact.whatsapp_user_id == user_id))


async def add_suppressed_phone(db: AsyncSession, phone_hash: bytes) -> bool:
    """Return whether it was not saved before."""
    query = text("INSERT INTO suppressed_phones (phone_hash) VALUES (:hash) ON CONFLICT DO NOTHING")
    return (await db.execute(query, {"hash": phone_hash})).rowcount == 1
