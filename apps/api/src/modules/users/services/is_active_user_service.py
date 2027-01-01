"""For other modules: can this person still log in? The caller opens the transaction."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.users.repositories.find_user_repository import is_active


async def is_active_user(db: AsyncSession, user_id: UUID) -> bool:
    return await is_active(db, user_id)
