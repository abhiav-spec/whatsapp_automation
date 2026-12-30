"""Add only, never edit. The database refuses changes too."""

from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.audit_log import AuditLog


def add_audit_log(db: AsyncSession, entry: AuditLog) -> None:
    db.add(entry)
