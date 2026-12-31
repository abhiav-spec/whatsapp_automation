"""One page of campaigns. Staff see only their own."""

from collections.abc import Sequence

from sqlalchemy import Row
from sqlalchemy.ext.asyncio import AsyncSession

from modules.campaigns.repositories import campaigns_repository
from modules.campaigns.validations.list_campaigns_validation import ListCampaignsInput
from shared.constants.roles import Role
from shared.database.models.campaign import Campaign
from shared.middleware.authenticate import CurrentUser


async def list_campaigns(
    db: AsyncSession, user: CurrentUser, filters: ListCampaignsInput
) -> tuple[Sequence[Row[tuple[Campaign, str, str]]], int]:
    only_of = None if user.role is Role.ADMIN else user.id
    async with db.begin():
        return await campaigns_repository.list_campaigns(db, filters, only_of)
