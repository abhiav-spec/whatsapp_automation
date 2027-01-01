"""For the webhooks module: facts about messages that were sent. The caller opens the transaction."""

from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.messages.repositories import message_repository


async def find_answered_message(db: AsyncSession, wamid: str) -> tuple[UUID, UUID] | None:
    """The campaign message with this Meta ID, and its customer."""
    return await message_repository.find_by_wamid(db, wamid)


async def has_messages_without_status(db: AsyncSession, after: datetime, before: datetime) -> bool:
    """Accepted by Meta in this time, and no news since."""
    return await message_repository.has_accepted(db, after, before)
