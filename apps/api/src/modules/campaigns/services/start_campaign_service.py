"""Decide if a campaign starts now or waits for its time."""

from shared.database.models.campaign import Campaign, CampaignStatus
from shared.utils.time_util import now


def start_or_schedule(campaign: Campaign) -> None:
    """A time that has already passed means now."""
    campaign.pause_reason = None
    if campaign.scheduled_at and campaign.scheduled_at > now():
        campaign.status = CampaignStatus.SCHEDULED
    else:
        campaign.status = CampaignStatus.SENDING
        campaign.started_at = campaign.started_at or now()
