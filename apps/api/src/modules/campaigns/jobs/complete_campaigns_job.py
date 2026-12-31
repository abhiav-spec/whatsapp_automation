"""Mark finished campaigns."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.campaigns.constants.campaign_constants import CHECK_EVERY
from modules.campaigns.repositories.campaigns_repository import (
    cancelled_campaigns,
    lock_campaigns_with_status,
)
from modules.messages.services.queue_messages_service import campaigns_still_sending, cancel_messages
from shared.database.models.campaign import CampaignStatus
from shared.utils.time_util import now


async def complete_campaigns_job(session_factory: async_sessionmaker[AsyncSession], *_) -> timedelta:
    async with session_factory() as db, db.begin():
        campaigns = await lock_campaigns_with_status(db, CampaignStatus.SENDING)
        busy = await campaigns_still_sending(db, [campaign.id for campaign in campaigns])
        for campaign in campaigns:
            if campaign.id not in busy:
                campaign.status, campaign.completed_at = CampaignStatus.COMPLETED, now()
        # A message that a sender held while its campaign was cancelled still waits in the queue.
        await cancel_messages(db, await cancelled_campaigns(db, now() - timedelta(days=1)))
    return CHECK_EVERY
