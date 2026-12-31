"""Close alerts whose problem was fixed in another module."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.alerts.repositories.clear_alerts_repository import close_open_alerts


async def clear_alerts(db: AsyncSession, keys: list[str], user_id: UUID) -> None:
    await close_open_alerts(db, keys, user_id)
