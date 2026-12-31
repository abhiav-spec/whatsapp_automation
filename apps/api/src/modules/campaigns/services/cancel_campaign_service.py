"""Stop for good. Messages that are already sent cannot be called back."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.alerts.services.clear_alerts_service import clear_alerts
from modules.audit_logs.constants.audit_actions import AuditAction
from modules.campaigns.services.campaign_log_service import log_campaign
from modules.campaigns.services.find_campaign_service import lock_campaign
from modules.messages.services.queue_messages_service import cancel_messages
from shared.database.models.campaign import Campaign, CampaignStatus
from shared.middleware.authenticate import CurrentUser


async def cancel_campaign(db: AsyncSession, user: CurrentUser, campaign_id: UUID, ip: str | None) -> Campaign:
    async with db.begin():
        campaign = await lock_campaign(
            db,
            user,
            campaign_id,
            CampaignStatus.DRAFT,
            CampaignStatus.PENDING_APPROVAL,
            CampaignStatus.SCHEDULED,
            CampaignStatus.SENDING,
            CampaignStatus.PAUSED,
        )
        campaign.status, campaign.pause_reason = CampaignStatus.CANCELLED, None
        await cancel_messages(db, [campaign.id])
        await clear_alerts(db, [f"campaign:{campaign.id}"], user.id)
        log_campaign(db, AuditAction.CAMPAIGN_CANCELLED, user, campaign, ip)
    return campaign
