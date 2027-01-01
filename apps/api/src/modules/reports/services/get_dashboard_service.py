"""Everything for the first page. Staff see the numbers of their own campaigns and follow-ups."""

from datetime import datetime, time, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from modules.alerts.services.list_alerts_service import count_open_alerts
from modules.follow_ups.services.list_follow_ups_service import count_open_follow_ups
from modules.reports.constants.report_constants import RECENT_CAMPAIGNS
from modules.reports.dto.get_dashboard_dto import CustomersDto, DashboardDto, RecentCampaignDto
from modules.reports.repositories.get_dashboard_repository import (
    count_campaigns,
    count_customers,
    count_messages_of,
    count_messages_since,
    newest_campaigns,
)
from modules.reports.utils.totals_util import add_up
from modules.whatsapp_account.services.get_daily_limit_service import is_sending_paused
from shared.config.settings import Settings
from shared.constants.consent import ConsentStatus
from shared.constants.roles import Role
from shared.middleware.authenticate import CurrentUser
from shared.utils.time_util import INDIA, now


async def get_dashboard(db: AsyncSession, settings: Settings, user: CurrentUser, days: int) -> DashboardDto:
    is_admin = user.role is Role.ADMIN
    only_of = None if is_admin else user.id
    since = first_moment(now(), days)
    number = settings.whatsapp_phone_number_id
    async with db.begin():
        messages = await count_messages_since(db, since, only_of)
        campaigns = await count_campaigns(db, only_of)
        recent = await newest_campaigns(db, only_of, RECENT_CAMPAIGNS)
        counts = await count_messages_of(db, [campaign.id for campaign, _ in recent])
        customers = await count_customers(db)
        return DashboardDto(
            since=since,
            messages=add_up(messages),
            campaigns=campaigns,
            recent_campaigns=[
                RecentCampaignDto(
                    id=campaign.id,
                    name=campaign.name,
                    status=campaign.status,
                    created_by_name=name,
                    created_at=campaign.created_at,
                    totals=add_up(counts.get(campaign.id, {})),
                )
                for campaign, name in recent
            ],
            customers=CustomersDto(
                total=sum(customers.values()),
                with_consent=customers.get(ConsentStatus.GRANTED, 0),
                opted_out=customers.get(ConsentStatus.OPTED_OUT, 0),
            ),
            open_follow_ups=await count_open_follow_ups(db, only_of),
            sending_paused=number is not None and await is_sending_paused(db, number),
            open_alerts=await count_open_alerts(db) if is_admin else None,
        )


def first_moment(moment: datetime, days: int) -> datetime:
    """Midnight in India. One day means today."""
    first_day = moment.astimezone(INDIA).date() - timedelta(days=days - 1)
    return datetime.combine(first_day, time(), INDIA)
