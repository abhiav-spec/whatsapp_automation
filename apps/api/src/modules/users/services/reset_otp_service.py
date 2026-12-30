"""Remove another admin's OTP, for a lost phone."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.auth.services.manage_account_service import remove_otp
from modules.users.services.change_account_service import lock_account, refuse_own_account
from shared.constants.roles import Role
from shared.errors.app_errors import RuleBroken
from shared.middleware.authenticate import CurrentUser


async def reset_otp(db: AsyncSession, admin: CurrentUser, user_id: UUID, ip_address: str | None) -> None:
    refuse_own_account(admin, user_id, "Another admin must reset your OTP.")
    async with db.begin():
        user = await lock_account(db, admin, user_id)
        if user.role is not Role.ADMIN:
            raise RuleBroken("Staff accounts do not use OTP.", code="no_otp")
        await remove_otp(db, user.id)
        write_audit_log(
            db,
            AuditAction.OTP_RESET,
            user_id=admin.id,
            record_type="user",
            record_id=user.id,
            ip_address=ip_address,
        )
