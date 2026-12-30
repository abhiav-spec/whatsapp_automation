"""Save a new account."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.constants.roles import Role
from shared.database.models.user import User


async def count_active_admins(db: AsyncSession) -> int:
    return await db.scalar(select(func.count()).where(User.role == Role.ADMIN, User.is_active)) or 0


async def add_user(db: AsyncSession, user: User) -> None:
    db.add(user)
    await db.flush()
