"""Accounts, sessions and OTP challenges created during login."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.user import LoginChallenge, RefreshToken, User, UserSession


async def lock_user_by_email(db: AsyncSession, email: str) -> User | None:
    """Locks the row, so wrong tries sent at the same moment are all counted."""
    return await db.scalar(select(User).where(User.email == email).with_for_update(key_share=True))


async def add_session(db: AsyncSession, session: UserSession, token: RefreshToken) -> None:
    db.add(session)
    await db.flush()
    db.add(token)


def add_challenge(db: AsyncSession, challenge: LoginChallenge) -> None:
    db.add(challenge)
