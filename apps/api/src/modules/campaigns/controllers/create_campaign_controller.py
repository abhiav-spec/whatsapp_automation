"""POST /campaigns"""

from fastapi import Request

from modules.campaigns.dto.campaign_dto import CampaignDto
from modules.campaigns.services.create_campaign_service import create_campaign
from modules.campaigns.validations.create_campaign_validation import CreateCampaignInput
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AnyUser


async def create_campaign_controller(
    body: CreateCampaignInput, request: Request, user: AnyUser, db: Db
) -> CampaignDto:
    return CampaignDto.of(await create_campaign(db, user, body, client_ip(request)))
