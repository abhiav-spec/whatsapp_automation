"""Lock one alert."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.alert import Alert


async def lock_alert(db: AsyncSession, alert_id: UUID) -> Alert | None:
    return await db.scalar(select(Alert).where(Alert.id == alert_id).with_for_update())
