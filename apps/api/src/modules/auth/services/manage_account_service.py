"""What the users module and the server commands may do to an account's login.

The caller opens the transaction, locks the user and writes the audit log.
"""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.auth.repositories.change_password_repository import end_all_logins
from modules.auth.repositories.otp_repository import delete_otp
from modules.auth.utils.password_util import hash_password
from shared.database.models.user import User


async def hash_new_password(password: str) -> str:
    return await hash_password(password)


async def set_temporary_password(db: AsyncSession, user: User, password: str) -> None:
    user.password_hash = await hash_password(password)
    user.must_change_password = True
    user.failed_login_count = 0
    user.locked_until = None
    await end_logins(db, user.id)


async def remove_otp(db: AsyncSession, user_id: UUID) -> None:
    await delete_otp(db, user_id)
    await end_logins(db, user_id)


async def end_logins(db: AsyncSession, user_id: UUID) -> None:
    await end_all_logins(db, user_id, datetime.now(UTC))
