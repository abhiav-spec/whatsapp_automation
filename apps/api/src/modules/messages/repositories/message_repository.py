"""Add, count and cancel messages."""

from collections.abc import Collection, Sequence
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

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


async def contacts_with_messages(db: AsyncSession, before: datetime, days: int, at_least: int) -> set[UUID]:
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
    return set(await db.scalars(query))
