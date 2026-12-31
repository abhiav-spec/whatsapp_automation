"""Limit per customer in 7 days."""

from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.messages.repositories.message_repository import contacts_with_messages


async def contacts_at_weekly_limit(db: AsyncSession, moment: datetime, limit: int) -> set[UUID]:
    """Customers who must not get another message at this moment."""
    return await contacts_with_messages(db, moment, days=7, at_least=limit)
