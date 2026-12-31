"""Staff see only their own campaigns. For them, another one does not exist."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.campaigns.repositories.campaigns_repository import find_campaign
from shared.constants.roles import Role
from shared.database.models.campaign import Campaign, CampaignStatus
from shared.errors.app_errors import NotFound, RuleBroken
from shared.middleware.authenticate import CurrentUser


async def find_own_campaign(
    db: AsyncSession, user: CurrentUser, campaign_id: UUID, *, lock: bool = False
) -> Campaign:
    campaign = await find_campaign(db, campaign_id, lock=lock)
    if campaign is None or (user.role is not Role.ADMIN and campaign.created_by != user.id):
        raise NotFound("This campaign does not exist.")
    return campaign


async def lock_campaign(
    db: AsyncSession, user: CurrentUser, campaign_id: UUID, *allowed: CampaignStatus
) -> Campaign:
    """Two changes at the same time happen one after the other, and the second sees the new status."""
    campaign = await find_own_campaign(db, user, campaign_id, lock=True)
    if campaign.status not in allowed:
        status = campaign.status.replace("_", " ")
        raise RuleBroken(f"This is not possible, because the campaign is {status}.", code="wrong_status")
    return campaign
