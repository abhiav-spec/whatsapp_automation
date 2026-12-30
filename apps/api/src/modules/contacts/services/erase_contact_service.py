"""Erase a customer's personal data for good."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.contacts.repositories.erase_contact_repository import erase
from modules.contacts.repositories.get_contact_repository import find_contact
from modules.contacts.services.get_contact_service import ContactNotFound
from shared.middleware.authenticate import CurrentUser


async def erase_contact(db: AsyncSession, admin: CurrentUser, contact_id: UUID) -> None:
    async with db.begin():
        if await find_contact(db, contact_id, lock=True) is None:
            raise ContactNotFound
        await erase(db, contact_id, admin.id)  # writes the audit log too
