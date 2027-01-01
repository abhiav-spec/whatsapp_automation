"""Read alerts."""

from collections.abc import Sequence

from sqlalchemy import Row, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from modules.alerts.validations.list_alerts_validation import ListAlertsInput
from shared.database.models.alert import Alert
from shared.database.models.user import User


async def list_alerts(
    db: AsyncSession, filters: ListAlertsInput
) -> tuple[Sequence[Row[tuple[Alert, str | None]]], int]:
    """The newest first, with the name of the admin who solved it."""
    rule = Alert.resolved_at.is_not(None) if filters.resolved else Alert.resolved_at.is_(None)
    newest = Alert.resolved_at if filters.resolved else Alert.created_at
    total = await db.scalar(select(func.count()).select_from(Alert).where(rule)) or 0
    query = (
        select(Alert, User.name)
        .outerjoin(User, User.id == Alert.resolved_by)
        .where(rule)
        .order_by(newest.desc(), Alert.id)
    )
    return (await db.execute(query.offset(filters.offset).limit(filters.page_size))).all(), total


async def count_open(db: AsyncSession) -> int:
    return await db.scalar(select(func.count()).select_from(Alert).where(Alert.resolved_at.is_(None))) or 0
