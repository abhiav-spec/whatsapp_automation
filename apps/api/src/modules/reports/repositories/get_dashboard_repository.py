"""Totals of many campaigns. only_of is a staff member, or None for everybody."""

from collections import defaultdict
from collections.abc import Collection, Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import Row, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.constants.consent import ConsentStatus
from shared.database.models.campaign import Campaign, CampaignStatus
from shared.database.models.contact import Contact
from shared.database.models.message import Message, MessageStatus
from shared.database.models.user import User


async def count_messages_since(
    db: AsyncSession, since: datetime, only_of: UUID | None
) -> dict[MessageStatus, int]:
    query = (
        select(Message.status, func.count())
        .where(Message.send_started_at >= since, ~Message.is_test)
        .group_by(Message.status)
    )
    if only_of is not None:
        query = query.join(Campaign, Campaign.id == Message.campaign_id).where(Campaign.created_by == only_of)
    return dict((await db.execute(query)).tuples().all())


async def count_campaigns(db: AsyncSession, only_of: UUID | None) -> dict[CampaignStatus, int]:
    query = select(Campaign.status, func.count()).group_by(Campaign.status)
    if only_of is not None:
        query = query.where(Campaign.created_by == only_of)
    return dict((await db.execute(query)).tuples().all())


async def newest_campaigns(
    db: AsyncSession, only_of: UUID | None, limit: int
) -> Sequence[Row[tuple[Campaign, str]]]:
    query = select(Campaign, User.name).join(User, User.id == Campaign.created_by)
    if only_of is not None:
        query = query.where(Campaign.created_by == only_of)
    return (await db.execute(query.order_by(Campaign.created_at.desc(), Campaign.id).limit(limit))).all()


async def count_messages_of(
    db: AsyncSession, campaign_ids: Collection[UUID]
) -> dict[UUID, dict[MessageStatus, int]]:
    query = (
        select(Message.campaign_id, Message.status, func.count())
        .where(Message.campaign_id.in_(campaign_ids), ~Message.is_test)
        .group_by(Message.campaign_id, Message.status)
    )
    found: dict[UUID, dict[MessageStatus, int]] = defaultdict(dict)
    for campaign_id, status, count in await db.execute(query):
        found[campaign_id][status] = count
    return found


async def count_customers(db: AsyncSession) -> dict[ConsentStatus, int]:
    query = select(Contact.consent_status, func.count()).where(Contact.erased_at.is_(None))
    return dict((await db.execute(query.group_by(Contact.consent_status))).tuples().all())
