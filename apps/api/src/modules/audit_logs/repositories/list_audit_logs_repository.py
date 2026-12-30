"""Read recorded actions, newest first."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.audit_log import AuditLog


async def list_by_user(db: AsyncSession, user_id: UUID, before: int | None, limit: int) -> Sequence[AuditLog]:
    query = select(AuditLog).where(AuditLog.user_id == user_id)
    if before is not None:
        query = query.where(AuditLog.id < before)
    return (await db.scalars(query.order_by(AuditLog.id.desc()).limit(limit))).all()
