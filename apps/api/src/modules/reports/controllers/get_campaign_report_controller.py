"""GET /campaigns/{id}/report"""

from uuid import UUID

from modules.reports.dto.get_campaign_report_dto import CampaignReportDto
from modules.reports.services.get_campaign_report_service import get_campaign_report
from shared.database.session import Db
from shared.middleware.portal import AppSettings
from shared.middleware.require_role import AnyUser


async def get_campaign_report_controller(
    campaign_id: UUID, user: AnyUser, db: Db, settings: AppSettings
) -> CampaignReportDto:
    return await get_campaign_report(db, settings, user, campaign_id)
