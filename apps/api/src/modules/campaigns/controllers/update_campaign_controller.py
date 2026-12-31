"""PATCH /campaigns/{id}"""

from uuid import UUID

from fastapi import Request

from modules.campaigns.dto.campaign_dto import CampaignDto
from modules.campaigns.services.update_campaign_service import update_campaign
from modules.campaigns.validations.update_campaign_validation import UpdateCampaignInput
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AnyUser


async def update_campaign_controller(
    campaign_id: UUID, body: UpdateCampaignInput, request: Request, user: AnyUser, db: Db
) -> CampaignDto:
    return CampaignDto.of(await update_campaign(db, user, campaign_id, body, client_ip(request)))
