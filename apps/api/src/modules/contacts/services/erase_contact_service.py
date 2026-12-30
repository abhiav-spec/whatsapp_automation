"""Erase a customer's personal data for good."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.contacts.repositories.erase_contact_repository import erase
from modules.contacts.services.lock_contact_service import lock_contact
from shared.middleware.authenticate import CurrentUser


async def erase_contact(db: AsyncSession, admin: CurrentUser, contact_id: UUID) -> None:
    async with db.begin():
        await lock_contact(db, contact_id)
        await erase(db, contact_id, admin.id)  # writes the audit log too
