"""Save one action, in the same transaction as the action itself."""

from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.repositories.audit_log_repository import add_audit_log
from shared.database.models.audit_log import AuditLog


def write_audit_log(
    db: AsyncSession,
    action: AuditAction,
    *,
    user_id: UUID | None,
    record_type: str,
    record_id: UUID | None = None,
    ip_address: str | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """user_id is who did it. Never put phone numbers, passwords or tokens in details."""
    entry = AuditLog(
        user_id=user_id,
        action=action.value,
        record_type=record_type,
        record_id=str(record_id) if record_id else None,
        ip_address=ip_address,
        details=details or {},
    )
    add_audit_log(db, entry)
