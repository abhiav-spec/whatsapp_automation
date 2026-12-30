"""Create an account with a temporary password."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.auth.services.manage_account_service import hash_new_password
from modules.users.repositories.create_user_repository import add_user
from modules.users.utils.temporary_password_util import new_temporary_password
from modules.users.validations.create_user_validation import CreateUserInput
from shared.database.errors import broken_rule
from shared.database.models.user import User
from shared.errors.app_errors import RuleBroken
from shared.middleware.authenticate import CurrentUser


async def create_user(
    db: AsyncSession, admin: CurrentUser, details: CreateUserInput, ip_address: str | None
) -> tuple[User, str]:
    password = new_temporary_password()
    user = User(
        name=details.name,
        email=details.email,
        role=details.role,
        password_hash=await hash_new_password(password),
        must_change_password=True,
        created_by=admin.id,
    )
    try:
        async with db.begin():
            await add_user(db, user)
            write_audit_log(
                db,
                AuditAction.USER_CREATED,
                user_id=admin.id,
                record_type="user",
                record_id=user.id,
                ip_address=ip_address,
                details={"role": user.role.value},
            )
    except IntegrityError as error:
        # The database decides, so two admins adding one email at the same moment are safe too.
        if broken_rule(error) != "users_email_unique":
            raise
        raise RuleBroken("An account with this email already exists.", code="email_in_use") from None
    return user, password
