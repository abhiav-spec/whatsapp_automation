"""Go on with a paused campaign."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.alerts.services.clear_alerts_service import clear_alerts
from modules.audit_logs.constants.audit_actions import AuditAction
from modules.campaigns.services.campaign_log_service import log_campaign
from modules.campaigns.services.check_campaign_service import get_usable_template
from modules.campaigns.services.find_campaign_service import lock_campaign
from modules.campaigns.services.start_campaign_service import start_or_schedule
from shared.database.models.campaign import Campaign, CampaignStatus
from shared.errors.app_errors import RuleBroken
from shared.middleware.authenticate import CurrentUser


async def resume_campaign(db: AsyncSession, user: CurrentUser, campaign_id: UUID, ip: str | None) -> Campaign:
    async with db.begin():
        campaign = await lock_campaign(db, user, campaign_id, CampaignStatus.PAUSED)
        template = await get_usable_template(db, campaign.template_id)
        if campaign.body_snapshot != template.body:
            raise RuleBroken(
                "The template was changed at Meta. Cancel this campaign and make a new one.",
                code="template_changed",
            )
        start_or_schedule(campaign)
        await clear_alerts(db, [f"campaign:{campaign.id}"], user.id)
        log_campaign(db, AuditAction.CAMPAIGN_RESUMED, user, campaign, ip)
    return campaign
