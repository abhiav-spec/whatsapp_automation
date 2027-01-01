"""Open follow-ups. The database allows only one open follow-up for each customer."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.follow_up import FollowUp, FollowUpStatus


async def find_open(db: AsyncSession, contact_id: UUID) -> UUID | None:
    query = select(FollowUp.id).where(FollowUp.contact_id == contact_id)
    return await db.scalar(query.where(FollowUp.status == FollowUpStatus.OPEN))


async def add_follow_up_once(db: AsyncSession, **values: Any) -> None:
    row = insert(FollowUp).values(**values)
    is_open = FollowUp.status == FollowUpStatus.OPEN
    await db.execute(row.on_conflict_do_nothing(index_elements=[FollowUp.contact_id], index_where=is_open))


async def newest_closing(db: AsyncSession, contact_id: UUID) -> datetime | None:
    return await db.scalar(select(func.max(FollowUp.closed_at)).where(FollowUp.contact_id == contact_id))
