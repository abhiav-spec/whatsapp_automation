"""For the messages module. The caller opens the transaction."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.alerts.services.raise_alert_service import raise_alert
from modules.campaigns.repositories.campaigns_repository import find_campaign
from shared.database.models.campaign import Campaign, CampaignStatus

ALERTS = {
    "template_problem": "A campaign was paused: Meta does not accept its template now.",
    "template_changed": "A campaign was paused: its template was changed at Meta after it was confirmed.",
    "unknown_error": "A campaign was paused: Meta refused a message with an error we do not know.",
}


async def get_sending_campaign(db: AsyncSession, campaign_id: UUID, *, lock: bool) -> Campaign:
    """Do not lock it for a test message. Confirming locks the campaign first and then the customers,
    so a sender that has locked a customer would wait for ever."""
    return await find_campaign(db, campaign_id, lock=lock)


async def pause_for_problem(db: AsyncSession, campaign: Campaign, reason: str) -> None:
    """The first problem counts. A campaign that is already paused or cancelled stays so."""
    if campaign.status is not CampaignStatus.SENDING:
        return
    campaign.status, campaign.pause_reason = CampaignStatus.PAUSED, reason
    await raise_alert(db, f"campaign:{campaign.id}", ALERTS[reason])
