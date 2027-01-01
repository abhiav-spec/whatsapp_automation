"""For automatic replies: a customer needs a person. The caller has locked the customer."""

from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.campaigns.services.sending_campaign_service import get_sending_campaign
from modules.follow_ups.constants.follow_up_reasons import FollowUpReason
from modules.follow_ups.repositories.open_follow_up_repository import (
    add_follow_up_once,
    find_open,
    newest_closing,
)
from modules.messages.services.message_facts_service import find_campaign_behind
from modules.users.services.is_active_user_service import is_active_user


async def has_open_follow_up(db: AsyncSession, contact_id: UUID) -> bool:
    return await find_open(db, contact_id) is not None


async def last_closed_at(db: AsyncSession, contact_id: UUID) -> datetime | None:
    return await newest_closing(db, contact_id)


async def open_follow_up(
    db: AsyncSession,
    contact_id: UUID,
    inbound_message_id: UUID,
    answered_message_id: UUID | None,
    reason: FollowUpReason,
) -> None:
    """If one is open already, nothing changes."""
    await add_follow_up_once(
        db,
        contact_id=contact_id,
        inbound_message_id=inbound_message_id,
        assigned_to=await _who_sent_it(db, contact_id, answered_message_id),
        reason=reason.value,
    )


async def _who_sent_it(db: AsyncSession, contact_id: UUID, answered_message_id: UUID | None) -> UUID | None:
    """The person behind the campaign that the customer answers. None: an admin picks it up."""
    campaign_id = await find_campaign_behind(db, contact_id, answered_message_id)
    if campaign_id is None:
        return None
    user_id = (await get_sending_campaign(db, campaign_id, lock=False)).created_by
    return user_id if await is_active_user(db, user_id) else None
