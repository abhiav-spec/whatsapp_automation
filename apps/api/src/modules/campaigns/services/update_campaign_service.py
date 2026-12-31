"""Change a draft."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.campaigns.services.campaign_log_service import log_campaign
from modules.campaigns.services.check_campaign_service import get_usable_template
from modules.campaigns.services.find_campaign_service import lock_campaign
from modules.campaigns.validations.update_campaign_validation import UpdateCampaignInput
from modules.tags.services.check_tags_service import check_tags_exist
from shared.database.models.campaign import Campaign, CampaignStatus
from shared.middleware.authenticate import CurrentUser


async def update_campaign(
    db: AsyncSession, user: CurrentUser, campaign_id: UUID, change: UpdateCampaignInput, ip: str | None
) -> Campaign:
    sent = change.model_dump(mode="json", include=change.model_fields_set)
    async with db.begin():
        campaign = await lock_campaign(db, user, campaign_id, CampaignStatus.DRAFT)
        if "template_id" in sent:
            await get_usable_template(db, change.template_id)
            campaign.template_id = change.template_id
        if "audience" in sent:
            await check_tags_exist(db, change.audience.tag_ids)
            campaign.audience = sent["audience"]
        if "variables" in sent:
            campaign.variable_map = sent["variables"]
        if "name" in sent:
            campaign.name = change.name
        log_campaign(db, AuditAction.CAMPAIGN_UPDATED, user, campaign, ip, {"changed": sorted(sent)})
    return campaign
