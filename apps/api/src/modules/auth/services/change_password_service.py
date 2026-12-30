"""Change your own password. The current one is needed."""

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.auth.repositories.change_password_repository import end_all_logins, lock_user
from modules.auth.utils.password_util import hash_password, password_matches, password_problem
from shared.errors.app_errors import NotLoggedIn, RuleBroken
from shared.middleware.authenticate import CurrentUser


async def change_password(
    db: AsyncSession, current: CurrentUser, old_password: str, new_password: str, ip_address: str | None
) -> None:
    problem = password_problem(new_password, current.email)
    if problem is None and new_password == old_password:
        problem = "The new password must be different from the current one."
    if problem:
        raise RuleBroken(problem, code="password_not_allowed")
    async with db.begin():
        user = await lock_user(db, current.id)
        if user is None or not user.is_active:
            raise NotLoggedIn
        if not await password_matches(user.password_hash, old_password):
            raise RuleBroken("The current password is wrong.", code="wrong_password")
        user.password_hash = await hash_password(new_password)
        user.must_change_password = False
        await end_all_logins(db, user.id, datetime.now(UTC), keep=current.session_id)
        write_audit_log(
            db,
            AuditAction.PASSWORD_CHANGED,
            user_id=user.id,
            record_type="user",
            record_id=user.id,
            ip_address=ip_address,
        )
