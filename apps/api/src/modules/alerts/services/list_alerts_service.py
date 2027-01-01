"""Problems, open or solved."""

from collections.abc import Sequence

from sqlalchemy import Row
from sqlalchemy.ext.asyncio import AsyncSession

from modules.alerts.repositories import list_alerts_repository
from modules.alerts.validations.list_alerts_validation import ListAlertsInput
from shared.database.models.alert import Alert


async def list_alerts(
    db: AsyncSession, filters: ListAlertsInput
) -> tuple[Sequence[Row[tuple[Alert, str | None]]], int]:
    async with db.begin():
        return await list_alerts_repository.list_alerts(db, filters)


async def count_open_alerts(db: AsyncSession) -> int:
    """For the dashboard. The caller opens the transaction."""
    return await list_alerts_repository.count_open(db)
