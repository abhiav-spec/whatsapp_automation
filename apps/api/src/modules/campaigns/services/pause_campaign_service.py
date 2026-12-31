"""Stop sending for now. Messages that wait stay in the queue."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.campaigns.constants.campaign_constants import PAUSED_BY_USER
from modules.campaigns.services.campaign_log_service import log_campaign
from modules.campaigns.services.find_campaign_service import lock_campaign
from shared.database.models.campaign import Campaign, CampaignStatus
from shared.middleware.authenticate import CurrentUser


async def pause_campaign(db: AsyncSession, user: CurrentUser, campaign_id: UUID, ip: str | None) -> Campaign:
    async with db.begin():
        campaign = await lock_campaign(
            db, user, campaign_id, CampaignStatus.SENDING, CampaignStatus.SCHEDULED
        )
        campaign.status, campaign.pause_reason = CampaignStatus.PAUSED, PAUSED_BY_USER
        log_campaign(db, AuditAction.CAMPAIGN_PAUSED, user, campaign, ip)
    return campaign
