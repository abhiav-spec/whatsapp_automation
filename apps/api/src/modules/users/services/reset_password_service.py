"""Give another user a new temporary password."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.auth.services.manage_account_service import set_temporary_password
from modules.users.services.change_account_service import lock_account, refuse_own_account
from modules.users.utils.temporary_password_util import new_temporary_password
from shared.middleware.authenticate import CurrentUser


async def reset_password(db: AsyncSession, admin: CurrentUser, user_id: UUID, ip_address: str | None) -> str:
    refuse_own_account(admin, user_id, "Use change password for your own account.")
    password = new_temporary_password()
    async with db.begin():
        user = await lock_account(db, admin, user_id)
        await set_temporary_password(db, user, password)
        write_audit_log(
            db,
            AuditAction.PASSWORD_RESET,
            user_id=admin.id,
            record_type="user",
            record_id=user.id,
            ip_address=ip_address,
        )
    return password
