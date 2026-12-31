"""GET /campaigns/{id}"""

from uuid import UUID

from modules.campaigns.dto.campaign_dto import CampaignDto
from modules.campaigns.dto.get_campaign_dto import CampaignDetailsDto
from modules.campaigns.services.get_campaign_service import get_campaign
from shared.database.session import Db
from shared.middleware.require_role import AnyUser


async def get_campaign_controller(campaign_id: UUID, user: AnyUser, db: Db) -> CampaignDetailsDto:
    campaign, template, messages = await get_campaign(db, user, campaign_id)
    return CampaignDetailsDto(
        **CampaignDto.of(campaign).model_dump(),
        template_name=template.name,
        body=campaign.body_snapshot or template.body,
        messages=messages,
    )
