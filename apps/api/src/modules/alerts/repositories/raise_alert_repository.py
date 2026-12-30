"""Keeps one open alert for each problem."""

from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.alert import Alert


async def add_alert_once(db: AsyncSession, key: str, message: str, details: dict[str, Any]) -> None:
    row = insert(Alert).values(alert_key=key, message=message, details=details)
    await db.execute(
        row.on_conflict_do_nothing(index_elements=[Alert.alert_key], index_where=Alert.resolved_at.is_(None))
    )
