"""Erase a customer's personal data for good."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.contacts.repositories.erase_contact_repository import erase
from modules.contacts.services.lock_contact_service import lock_contact
from modules.imports.services.forget_rejected_rows_service import forget_rejected_rows
from shared.middleware.authenticate import CurrentUser


async def erase_contact(db: AsyncSession, admin: CurrentUser, contact_id: UUID) -> None:
    async with db.begin():
        contact = await lock_contact(db, contact_id)
        await forget_rejected_rows(db, contact.phone)
        await erase(db, contact_id, admin.id)  # writes the audit log too
