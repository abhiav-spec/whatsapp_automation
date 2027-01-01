"""Results of one campaign. Staff see only their own."""

from collections import Counter
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.campaigns.services.find_campaign_service import find_own_campaign
from modules.campaigns.utils.cost_util import estimate_cost
from modules.reports.dto.get_campaign_report_dto import CampaignReportDto, FailureDto
from modules.reports.repositories.get_campaign_report_repository import (
    count_results,
    count_who_opted_out,
    count_who_replied,
    name_of_user,
)
from modules.reports.utils.error_text_util import error_text
from modules.reports.utils.totals_util import add_up
from shared.config.settings import Settings
from shared.database.models.message import MessageStatus
from shared.middleware.authenticate import CurrentUser


async def get_campaign_report(
    db: AsyncSession, settings: Settings, user: CurrentUser, campaign_id: UUID
) -> CampaignReportDto:
    async with db.begin():
        campaign = await find_own_campaign(db, user, campaign_id)
        rows = await count_results(db, campaign_id)
        replied = await count_who_replied(db, campaign_id)
        opted_out = await count_who_opted_out(db, campaign_id)
        created_by_name = await name_of_user(db, campaign.created_by)

    statuses, skipped, failed = Counter(), Counter(), Counter()
    for status, skip_reason, error_code, count in rows:
        statuses[status] += count
        if status is MessageStatus.SKIPPED:
            skipped[skip_reason] += count
        elif status is MessageStatus.FAILED:
            failed[error_code] += count
    totals = add_up(statuses)
    return CampaignReportDto(
        campaign_id=campaign.id,
        name=campaign.name,
        status=campaign.status,
        created_by_name=created_by_name,
        started_at=campaign.started_at,
        completed_at=campaign.completed_at,
        totals=totals,
        skipped_because=dict(skipped.most_common()),
        failures=[
            FailureDto(error_code=code, reason=error_text(code), count=count)
            for code, count in failed.most_common()
        ],
        replied=replied,
        opted_out=opted_out,
        estimated_cost=campaign.estimated_cost,
        cost_of_delivered=estimate_cost(totals.delivered, settings.marketing_rate_inr),
    )
