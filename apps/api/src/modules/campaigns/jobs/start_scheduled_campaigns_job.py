"""Start campaigns when their time comes."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.alerts.services.raise_alert_service import raise_alert
from modules.campaigns.constants.campaign_constants import CHECK_EVERY, TEMPLATE_PROBLEM
from modules.campaigns.repositories.campaigns_repository import lock_due_campaigns
from modules.campaigns.services.start_campaign_service import start_or_schedule
from modules.templates.services.get_template_service import get_template
from shared.database.models.campaign import CampaignStatus
from shared.utils.time_util import now


async def start_scheduled_campaigns_job(session_factory: async_sessionmaker[AsyncSession], *_) -> timedelta:
    async with session_factory() as db, db.begin():
        for campaign in await lock_due_campaigns(db, now()):
            template = await get_template(db, campaign.template_id)
            if template and template.can_use:
                start_or_schedule(campaign)
                continue
            # Meta may have paused the template since the campaign was confirmed.
            campaign.status, campaign.pause_reason = CampaignStatus.PAUSED, TEMPLATE_PROBLEM
            await raise_alert(
                db, f"campaign:{campaign.id}", "A campaign did not start: its template cannot be used now."
            )
    return CHECK_EVERY
