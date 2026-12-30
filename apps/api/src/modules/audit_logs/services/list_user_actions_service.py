"""What one user did. The caller opens the transaction."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.repositories.list_audit_logs_repository import list_by_user
from shared.database.models.audit_log import AuditLog


async def list_user_actions(
    db: AsyncSession, user_id: UUID, before: int | None, limit: int
) -> tuple[Sequence[AuditLog], int | None]:
    """Return one page, and the ID to send as `before` for the next page, or None at the end."""
    rows = await list_by_user(db, user_id, before, limit + 1)
    page = rows[:limit]
    return page, page[-1].id if len(rows) > limit else None
