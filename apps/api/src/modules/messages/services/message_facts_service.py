"""For other modules: facts about messages that were sent. The caller opens the transaction."""

from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.messages.repositories import message_repository
from shared.utils.time_util import now

ANSWERS_COME_WITHIN = timedelta(days=7)


async def find_answered_message(db: AsyncSession, wamid: str) -> tuple[UUID, UUID] | None:
    """The campaign message with this Meta ID, and its customer."""
    return await message_repository.find_by_wamid(db, wamid)


async def find_campaign_behind(
    db: AsyncSession, contact_id: UUID, answered_message_id: UUID | None
) -> UUID | None:
    """The campaign that the customer answers. Most people do not mark a message as answered."""
    if answered_message_id:
        return await message_repository.campaign_of(db, answered_message_id)
    return await message_repository.newest_campaign_for(db, contact_id, now() - ANSWERS_COME_WITHIN)


async def has_messages_without_status(db: AsyncSession, after: datetime, before: datetime) -> bool:
    """Accepted by Meta in this time, and no news since."""
    return await message_repository.has_accepted(db, after, before)
