"""GET /campaigns/{id}/preview"""

from uuid import UUID

from modules.campaigns.dto.preview_campaign_dto import PreviewDto
from modules.campaigns.services.preview_campaign_service import preview_campaign
from shared.database.session import Db
from shared.middleware.portal import AppSettings
from shared.middleware.require_role import AnyUser


async def preview_campaign_controller(
    campaign_id: UUID, user: AnyUser, db: Db, settings: AppSettings
) -> PreviewDto:
    return await preview_campaign(db, user, settings, campaign_id)
