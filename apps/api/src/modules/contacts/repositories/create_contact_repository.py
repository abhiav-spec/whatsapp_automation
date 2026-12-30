"""Save a new customer."""

from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.contact import Contact


async def add_contact(db: AsyncSession, contact: Contact) -> None:
    db.add(contact)
    await db.flush()
