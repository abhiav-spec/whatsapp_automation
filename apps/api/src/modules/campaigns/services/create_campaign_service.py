"""Save a new draft."""

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.campaigns.services.campaign_log_service import log_campaign
from modules.campaigns.services.check_campaign_service import get_usable_template
from modules.campaigns.validations.create_campaign_validation import CreateCampaignInput
from modules.tags.services.check_tags_service import check_tags_exist
from shared.database.models.campaign import Campaign
from shared.middleware.authenticate import CurrentUser


async def create_campaign(
    db: AsyncSession, user: CurrentUser, details: CreateCampaignInput, ip: str | None
) -> Campaign:
    async with db.begin():
        await get_usable_template(db, details.template_id)
        await check_tags_exist(db, details.audience.tag_ids)
        saved = details.model_dump(mode="json")
        campaign = Campaign(
            name=details.name,
            template_id=details.template_id,
            variable_map=saved["variables"],
            audience=saved["audience"],
            created_by=user.id,
        )
        db.add(campaign)
        await db.flush()
        log_campaign(db, AuditAction.CAMPAIGN_CREATED, user, campaign, ip)
    return campaign
