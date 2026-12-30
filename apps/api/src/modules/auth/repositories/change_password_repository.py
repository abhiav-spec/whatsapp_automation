"""The user's own row, and their logins."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.user import LoginChallenge, User, UserSession


async def lock_user(db: AsyncSession, user_id: UUID) -> User | None:
    query = select(User).where(User.id == user_id).with_for_update(key_share=True)
    # populate_existing: read the row again, even if this request has already loaded it.
    return await db.scalar(query, execution_options={"populate_existing": True})


async def end_all_logins(db: AsyncSession, user_id: UUID, now: datetime, keep: UUID | None = None) -> None:
    """End every login of this user, including those waiting for an OTP code."""
    query = update(UserSession).where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
    if keep is not None:
        query = query.where(UserSession.id != keep)
    await db.execute(query.values(revoked_at=now))
    await db.execute(delete(LoginChallenge).where(LoginChallenge.user_id == user_id))
