"""Read and lock campaigns."""

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import Row, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from modules.campaigns.validations.list_campaigns_validation import ListCampaignsInput
from shared.database.models.campaign import Campaign, CampaignStatus
from shared.database.models.template import Template
from shared.database.models.user import User


async def find_campaign(db: AsyncSession, campaign_id: UUID, *, lock: bool = False) -> Campaign | None:
    query = select(Campaign).where(Campaign.id == campaign_id)
    return await db.scalar(query.with_for_update() if lock else query)


async def list_campaigns(
    db: AsyncSession, filters: ListCampaignsInput, only_of: UUID | None
) -> tuple[Sequence[Row[tuple[Campaign, str, str]]], int]:
    rules = []
    if only_of is not None:
        rules.append(Campaign.created_by == only_of)
    if filters.created_by is not None:
        rules.append(Campaign.created_by == filters.created_by)
    if filters.status is not None:
        rules.append(Campaign.status == filters.status)
    if filters.search:
        rules.append(Campaign.name.icontains(filters.search, autoescape=True))
    total = await db.scalar(select(func.count()).select_from(Campaign).where(*rules)) or 0
    query = (
        select(Campaign, Template.name, User.name)
        .join(Template, Template.id == Campaign.template_id)
        .join(User, User.id == Campaign.created_by)
        .where(*rules)
        .order_by(Campaign.created_at.desc(), Campaign.id)
    )
    return (await db.execute(query.offset(filters.offset).limit(filters.page_size))).all(), total


async def lock_due_campaigns(db: AsyncSession, moment: datetime) -> Sequence[Campaign]:
    query = select(Campaign).where(
        Campaign.status == CampaignStatus.SCHEDULED, Campaign.scheduled_at <= moment
    )
    return (await db.scalars(query.with_for_update(skip_locked=True))).all()


async def lock_campaigns_with_status(db: AsyncSession, status: CampaignStatus) -> Sequence[Campaign]:
    query = select(Campaign).where(Campaign.status == status)
    return (await db.scalars(query.with_for_update(skip_locked=True))).all()


async def cancelled_campaigns(db: AsyncSession, since: datetime) -> Sequence[UUID]:
    query = select(Campaign.id).where(
        Campaign.status == CampaignStatus.CANCELLED, Campaign.updated_at > since
    )
    return (await db.scalars(query)).all()
