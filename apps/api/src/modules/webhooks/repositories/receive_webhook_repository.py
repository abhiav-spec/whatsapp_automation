"""Save events and give them out."""

from collections.abc import Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from modules.webhooks.constants.webhook_constants import MAX_FAULTS
from shared.database.models.webhook_event import WebhookEvent


async def add_new_events(db: AsyncSession, rows: Sequence[dict[str, Any]]) -> None:
    """An event that is already saved is left alone."""
    await db.execute(insert(WebhookEvent).on_conflict_do_nothing(index_elements=["event_key"]), rows)


async def lock_waiting_events(db: AsyncSession, lost_since: datetime, limit: int) -> Sequence[WebhookEvent]:
    query = (
        select(WebhookEvent)
        .where(
            WebhookEvent.processed_at.is_(None),
            WebhookEvent.attempts < MAX_FAULTS,
            or_(WebhookEvent.published_at.is_(None), WebhookEvent.published_at < lost_since),
        )
        .order_by(WebhookEvent.id)
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    return (await db.scalars(query)).all()


async def lock_event(db: AsyncSession, event_id: int) -> WebhookEvent | None:
    return await db.scalar(select(WebhookEvent).where(WebhookEvent.id == event_id).with_for_update())


async def save_fault(db: AsyncSession, event_id: int, error: str) -> None:
    change = update(WebhookEvent).where(WebhookEvent.id == event_id)
    await db.execute(change.values(attempts=WebhookEvent.attempts + 1, last_error=error))


async def delete_events(db: AsyncSession, before: datetime) -> None:
    await db.execute(delete(WebhookEvent).where(WebhookEvent.received_at < before))


async def last_received_at(db: AsyncSession) -> datetime | None:
    return await db.scalar(select(func.max(WebhookEvent.received_at)))
