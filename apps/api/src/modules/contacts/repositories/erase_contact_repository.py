"""Erase personal data. The rules are in the database function erase_contact."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession


async def erase(db: AsyncSession, contact_id: UUID, admin_id: UUID) -> None:
    await db.execute(select(func.erase_contact(contact_id, admin_id)))
