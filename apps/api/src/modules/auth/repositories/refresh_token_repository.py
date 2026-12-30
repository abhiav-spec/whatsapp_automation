"""Refresh tokens and the session they belong to."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.user import RefreshToken, User, UserSession


async def lock_session_by_token(
    db: AsyncSession, token_hash: bytes
) -> tuple[RefreshToken, UserSession, User] | None:
    """Locks the session first, so two refreshes of one login never run at the same time."""
    session = await db.scalar(
        select(UserSession)
        .join(RefreshToken, RefreshToken.session_id == UserSession.id)
        .where(RefreshToken.token_hash == token_hash)
        .with_for_update(of=UserSession, key_share=True)
    )
    if session is None:
        return None
    token = await db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    user = await db.get_one(User, session.user_id)
    return token, session, user


def add_refresh_token(db: AsyncSession, token: RefreshToken) -> None:
    db.add(token)
