"""POST /campaigns/{id}/resume"""

from uuid import UUID

from fastapi import Request

from modules.campaigns.dto.campaign_dto import CampaignDto
from modules.campaigns.services.resume_campaign_service import resume_campaign
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AnyUser


async def resume_campaign_controller(
    campaign_id: UUID, request: Request, user: AnyUser, db: Db
) -> CampaignDto:
    return CampaignDto.of(await resume_campaign(db, user, campaign_id, client_ip(request)))
