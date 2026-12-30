"""Account work done from the server's terminal, when no admin can do it in the portal."""

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.auth.repositories.change_password_repository import end_all_logins
from modules.auth.repositories.login_repository import lock_user_by_email
from modules.auth.repositories.otp_repository import delete_otp
from modules.auth.utils.password_util import hash_password, password_problem
from modules.users.repositories.create_user_repository import add_user, count_active_admins
from shared.constants.roles import Role
from shared.database.models.user import User
from shared.errors.app_errors import NotFound, RuleBroken

FROM_TERMINAL = {"from": "server terminal"}


async def create_first_admin(db: AsyncSession, name: str, email: str, password: str) -> None:
    if problem := password_problem(password, email):
        raise RuleBroken(problem)
    async with db.begin():
        if await count_active_admins(db):
            raise RuleBroken("An admin already exists. That admin can create other accounts.")
        if await lock_user_by_email(db, email):
            raise RuleBroken("An account with this email already exists.")
        user = User(
            name=name,
            email=email,
            password_hash=await hash_password(password),
            role=Role.ADMIN,
            must_change_password=False,
        )
        await add_user(db, user)
        _record(db, AuditAction.USER_CREATED, user)


async def reset_password(db: AsyncSession, email: str, password: str) -> None:
    if problem := password_problem(password, email):
        raise RuleBroken(problem)
    async with db.begin():
        user = await _find(db, email)
        user.password_hash = await hash_password(password)
        user.must_change_password = True
        user.failed_login_count = 0
        user.locked_until = None
        await end_all_logins(db, user.id, datetime.now(UTC))
        _record(db, AuditAction.PASSWORD_RESET, user)


async def reset_otp(db: AsyncSession, email: str) -> None:
    async with db.begin():
        user = await _find(db, email)
        await delete_otp(db, user.id)
        await end_all_logins(db, user.id, datetime.now(UTC))
        _record(db, AuditAction.OTP_RESET, user)


async def _find(db: AsyncSession, email: str) -> User:
    user = await lock_user_by_email(db, email)
    if user is None:
        raise NotFound("No account has this email.")
    return user


def _record(db: AsyncSession, action: AuditAction, user: User) -> None:
    write_audit_log(db, action, user_id=None, record_type="user", record_id=user.id, details=FROM_TERMINAL)
