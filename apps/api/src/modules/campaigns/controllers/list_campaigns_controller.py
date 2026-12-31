"""GET /campaigns"""

from typing import Annotated

from fastapi import Query

from modules.campaigns.dto.campaign_dto import CampaignDto
from modules.campaigns.dto.list_campaigns_dto import CampaignInListDto
from modules.campaigns.services.list_campaigns_service import list_campaigns
from modules.campaigns.validations.list_campaigns_validation import ListCampaignsInput
from shared.database.session import Db
from shared.dto.page_dto import PageDto
from shared.middleware.require_role import AnyUser


async def list_campaigns_controller(
    filters: Annotated[ListCampaignsInput, Query()], user: AnyUser, db: Db
) -> PageDto[CampaignInListDto]:
    rows, total = await list_campaigns(db, user, filters)
    items = [
        CampaignInListDto(
            **CampaignDto.of(campaign).model_dump(), template_name=template_name, created_by_name=user_name
        )
        for campaign, template_name, user_name in rows
    ]
    return PageDto(items=items, total=total, page=filters.page, page_size=filters.page_size)
