"""One campaign in the list."""

from modules.campaigns.dto.campaign_dto import CampaignDto


class CampaignInListDto(CampaignDto):
    template_name: str
    created_by_name: str
