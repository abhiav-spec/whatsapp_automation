"""POST /campaigns/{id}/approve"""

from uuid import UUID

from fastapi import Request

from modules.campaigns.dto.campaign_dto import CampaignDto
from modules.campaigns.services.approve_campaign_service import approve_campaign
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AdminUser


async def approve_campaign_controller(
    campaign_id: UUID, request: Request, user: AdminUser, db: Db
) -> CampaignDto:
    return CampaignDto.of(await approve_campaign(db, user, campaign_id, client_ip(request)))
