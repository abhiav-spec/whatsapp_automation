"""Tell admins about a problem."""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from modules.alerts.repositories.raise_alert_repository import add_alert_once


async def raise_alert(
    db: AsyncSession, key: str, message: str, details: dict[str, Any] | None = None
) -> None:
    await add_alert_once(db, key, message, details or {})
