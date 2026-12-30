"""Find and end one session."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.constants.roles import Role
from shared.database.models.user import RefreshToken, UserSession


async def find_session_id(db: AsyncSession, token_hash: bytes) -> UUID | None:
    return await db.scalar(select(RefreshToken.session_id).where(RefreshToken.token_hash == token_hash))


async def end_session(db: AsyncSession, session_id: UUID, portal: Role, now: datetime) -> UUID | None:
    """Return the user's ID, or None if the session had already ended."""
    return await db.scalar(
        update(UserSession)
        .where(UserSession.id == session_id, UserSession.portal == portal, UserSession.revoked_at.is_(None))
        .values(revoked_at=now)
        .returning(UserSession.user_id)
    )
