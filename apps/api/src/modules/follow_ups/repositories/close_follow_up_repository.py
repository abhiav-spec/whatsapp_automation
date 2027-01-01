"""Lock one follow-up."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.follow_up import FollowUp


async def lock_follow_up(db: AsyncSession, follow_up_id: UUID) -> FollowUp | None:
    return await db.scalar(select(FollowUp).where(FollowUp.id == follow_up_id).with_for_update())
