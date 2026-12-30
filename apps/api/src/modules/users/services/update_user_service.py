"""Rename an account, or switch it on or off."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.auth.services.manage_account_service import end_logins
from modules.users.services.change_account_service import lock_account, refuse_own_account
from modules.users.validations.update_user_validation import UpdateUserInput
from shared.database.models.user import User
from shared.middleware.authenticate import CurrentUser


async def update_user(
    db: AsyncSession, admin: CurrentUser, user_id: UUID, change: UpdateUserInput, ip_address: str | None
) -> User:
    if change.is_active is False:
        refuse_own_account(admin, user_id, "You cannot disable your own account.")
    async with db.begin():
        user = await lock_account(db, admin, user_id)
        actions = []
        if change.name is not None and change.name != user.name:
            user.name = change.name
            actions.append(AuditAction.USER_RENAMED)
        if change.is_active is not None and change.is_active != user.is_active:
            user.is_active = change.is_active
            actions.append(AuditAction.USER_ENABLED if user.is_active else AuditAction.USER_DISABLED)
            await end_logins(db, user.id)
        for action in actions:
            write_audit_log(
                db, action, user_id=admin.id, record_type="user", record_id=user.id, ip_address=ip_address
            )
    return user
