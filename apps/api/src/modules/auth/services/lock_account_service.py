"""Count wrong passwords and codes, and lock the account after too many."""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.auth.constants.session_constants import LOCK_TIME, MAX_WRONG_TRIES
from shared.database.models.user import User


def is_locked(user: User, now: datetime) -> bool:
    return user.locked_until is not None and user.locked_until > now


def count_wrong_try(db: AsyncSession, user: User, now: datetime, ip_address: str | None, step: str) -> bool:
    """Return True if this try locked the account. The user's row must be locked by the caller."""
    user.failed_login_count += 1
    if user.failed_login_count < MAX_WRONG_TRIES:
        return False
    user.failed_login_count = 0
    user.locked_until = now + LOCK_TIME
    write_audit_log(
        db,
        AuditAction.ACCOUNT_LOCKED,
        user_id=None,
        record_type="user",
        record_id=user.id,
        ip_address=ip_address,
        details={"step": step},
    )
    return True
