"""Close open alerts by their key."""

from uuid import UUID

from sqlalchemy import func, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.alert import Alert


async def close_open_alerts(db: AsyncSession, keys: list[str], user_id: UUID) -> None:
    query = update(Alert).where(Alert.alert_key.in_(keys), Alert.resolved_at.is_(None))
    await db.execute(query.values(resolved_by=user_id, resolved_at=func.now()))
