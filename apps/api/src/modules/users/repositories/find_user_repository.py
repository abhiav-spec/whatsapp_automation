"""Find accounts by ID."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.user import User


async def user_exists(db: AsyncSession, user_id: UUID) -> bool:
    return await db.scalar(select(User.id).where(User.id == user_id)) is not None


async def is_active(db: AsyncSession, user_id: UUID) -> bool:
    return bool(await db.scalar(select(User.is_active).where(User.id == user_id)))


async def lock_users(db: AsyncSession, *user_ids: UUID) -> dict[UUID, User]:
    """Locks in the order of the IDs, so two requests never wait for each other forever."""
    query = select(User).where(User.id.in_(user_ids)).order_by(User.id).with_for_update(key_share=True)
    # populate_existing: read the rows again, even if this request has already loaded them.
    users = await db.scalars(query, execution_options={"populate_existing": True})
    return {user.id: user for user in users}
