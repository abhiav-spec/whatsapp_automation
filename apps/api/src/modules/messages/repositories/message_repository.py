"""Add, count and cancel messages."""

from collections.abc import Collection, Sequence
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import and_, func, insert, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.campaign import Campaign, CampaignStatus
from shared.database.models.message import Message, MessageStatus

NOT_FINISHED = (MessageStatus.QUEUED, MessageStatus.SENDING)
DID_NOT_REACH = (MessageStatus.QUEUED, MessageStatus.SKIPPED, MessageStatus.FAILED)


async def add_messages(db: AsyncSession, rows: Sequence[dict[str, Any]]) -> None:
    await db.execute(insert(Message), rows)


async def count_by_status(db: AsyncSession, campaign_id: UUID) -> dict[MessageStatus, int]:
    query = select(Message.status, func.count()).where(Message.campaign_id == campaign_id, ~Message.is_test)
    return dict((await db.execute(query.group_by(Message.status))).tuples().all())


async def count_tests(db: AsyncSession, campaign_id: UUID) -> int:
    query = select(func.count()).select_from(Message)
    return await db.scalar(query.where(Message.campaign_id == campaign_id, Message.is_test)) or 0


async def skip_queued(db: AsyncSession, campaign_ids: Collection[UUID], reason: str) -> None:
    # A row that a sender has locked is left alone. Waiting for it could block both sides for ever,
    # and the database does not let the sender go on, because the campaign is no longer sending.
    waiting = (
        select(Message.id)
        .where(Message.campaign_id.in_(campaign_ids), Message.status == MessageStatus.QUEUED)
        .with_for_update(skip_locked=True)
    )
    change = update(Message).where(Message.id.in_(waiting))
    await db.execute(
        change.values(status=MessageStatus.SKIPPED, skip_reason=reason),
        execution_options={"synchronize_session": False},
    )


async def campaigns_with_work(db: AsyncSession, campaign_ids: Collection[UUID]) -> set[UUID]:
    query = select(Message.campaign_id).distinct()
    query = query.where(
        Message.campaign_id.in_(campaign_ids), Message.status.in_(NOT_FINISHED), ~Message.is_test
    )
    return set(await db.scalars(query))


async def contacts_with_messages(
    db: AsyncSession, before: datetime, days: int, at_least: int, only: UUID | None = None
) -> set[UUID]:
    """Customers who got this many messages in the days before a moment. Tests do not count."""
    query = (
        select(Message.contact_id)
        .where(
            Message.send_started_at > before - timedelta(days=days),
            Message.status.not_in(DID_NOT_REACH),
            ~Message.is_test,
        )
        .group_by(Message.contact_id)
        .having(func.count() >= at_least)
    )
    if only is not None:
        query = query.where(Message.contact_id == only)
    return set(await db.scalars(query))


async def lock_message(db: AsyncSession, message_id: UUID) -> Message | None:
    query = select(Message).where(Message.id == message_id).with_for_update()
    return await db.scalar(query.execution_options(populate_existing=True))


async def contact_of(db: AsyncSession, message_id: UUID) -> UUID | None:
    return await db.scalar(select(Message.contact_id).where(Message.id == message_id))


async def lock_ready_messages(db: AsyncSession, moment: datetime, lost_since: datetime, limit: int):
    """The oldest messages that may go to RabbitMQ now. Tests go first."""
    query = (
        select(Message)
        .join(Campaign, Campaign.id == Message.campaign_id)
        .where(
            Message.status == MessageStatus.QUEUED,
            Message.next_attempt_at <= moment,
            or_(Message.published_at.is_(None), Message.published_at < lost_since),
            or_(Message.is_test, Campaign.status == CampaignStatus.SENDING),
        )
        .order_by(Message.is_test.desc(), Message.next_attempt_at, Message.created_at, Message.id)
        .limit(limit)
        .with_for_update(of=Message, skip_locked=True)
    )
    return (await db.scalars(query)).all()


async def recent_contacts(
    db: AsyncSession, started_since: datetime, published_since: datetime, among: Collection[UUID]
) -> tuple[int, set[UUID]]:
    """How many customers have a message that was started or is on its way, and which of these are they."""
    on_its_way = and_(Message.status == MessageStatus.QUEUED, Message.published_at >= published_since)
    rule = or_(Message.send_started_at > started_since, on_its_way)
    total = await db.scalar(select(func.count(Message.contact_id.distinct())).where(rule)) or 0
    query = select(Message.contact_id).distinct().where(rule, Message.contact_id.in_(among))
    return total, set(await db.scalars(query))


async def skip_old_tests(db: AsyncSession, before: datetime) -> None:
    waiting = (
        select(Message.id)
        .where(Message.is_test, Message.status == MessageStatus.QUEUED, Message.created_at < before)
        .with_for_update(skip_locked=True)
    )
    change = update(Message).where(Message.id.in_(waiting))
    await db.execute(
        change.values(status=MessageStatus.SKIPPED, skip_reason="test_expired"),
        execution_options={"synchronize_session": False},
    )


async def mark_stuck(db: AsyncSession, started_before: datetime) -> int:
    waiting = (
        select(Message.id)
        .where(Message.status == MessageStatus.SENDING, Message.send_started_at < started_before)
        .with_for_update(skip_locked=True)
    )
    change = update(Message).where(Message.id.in_(waiting)).values(status=MessageStatus.UNKNOWN)
    return (await db.execute(change, execution_options={"synchronize_session": False})).rowcount


async def find_by_wamid(db: AsyncSession, wamid: str) -> tuple[UUID, UUID] | None:
    """The message and its customer."""
    query = select(Message.id, Message.contact_id).where(Message.wamid == wamid)
    return (await db.execute(query)).tuples().one_or_none()


async def count_unknown(db: AsyncSession, after: datetime, before: datetime) -> int:
    query = select(func.count()).select_from(Message).where(Message.status == MessageStatus.UNKNOWN)
    return await db.scalar(query.where(Message.send_started_at.between(after, before))) or 0


async def has_accepted(db: AsyncSession, after: datetime, before: datetime) -> bool:
    query = select(Message.id).where(Message.status == MessageStatus.ACCEPTED)
    return await db.scalar(query.where(Message.accepted_at.between(after, before)).limit(1)) is not None


async def campaign_of(db: AsyncSession, message_id: UUID) -> UUID | None:
    return await db.scalar(select(Message.campaign_id).where(Message.id == message_id))


async def newest_campaign_for(db: AsyncSession, contact_id: UUID, since: datetime) -> UUID | None:
    """The campaign that wrote to this customer last."""
    query = select(Message.campaign_id).where(
        Message.contact_id == contact_id,
        Message.send_started_at > since,
        Message.status.not_in(DID_NOT_REACH),
    )
    return await db.scalar(query.order_by(Message.send_started_at.desc()).limit(1))
