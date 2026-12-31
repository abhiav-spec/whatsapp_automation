"""One campaign with its text and progress."""

from modules.campaigns.dto.campaign_dto import CampaignDto
from shared.database.models.message import MessageStatus


class CampaignDetailsDto(CampaignDto):
    template_name: str
    body: str  # as confirmed, or as it is now for a draft
    messages: dict[MessageStatus, int]  # without tests
