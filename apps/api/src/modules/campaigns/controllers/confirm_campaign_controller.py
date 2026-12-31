"""POST /campaigns/{id}/confirm"""

from uuid import UUID

from fastapi import Request

from modules.campaigns.dto.campaign_dto import CampaignDto
from modules.campaigns.services.confirm_campaign_service import confirm_campaign
from modules.campaigns.validations.confirm_campaign_validation import ConfirmCampaignInput
from shared.database.session import Db
from shared.middleware.portal import AppSettings
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AnyUser


async def confirm_campaign_controller(
    campaign_id: UUID,
    body: ConfirmCampaignInput,
    request: Request,
    user: AnyUser,
    db: Db,
    settings: AppSettings,
) -> CampaignDto:
    campaign = await confirm_campaign(db, user, settings, campaign_id, body, client_ip(request))
    return CampaignDto.of(campaign)
