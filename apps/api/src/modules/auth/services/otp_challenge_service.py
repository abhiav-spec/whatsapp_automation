"""Rules shared by the three OTP steps."""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from modules.alerts.services.raise_alert_service import raise_alert
from modules.auth.repositories.otp_repository import lock_challenge
from modules.auth.services.lock_account_service import count_wrong_try, is_locked
from shared.constants.roles import Role
from shared.database.models.user import LoginChallenge, User
from shared.errors.app_errors import NotLoggedIn
from shared.utils.token_util import hash_token

LOGIN_AGAIN = "Please log in again."


class WrongCode(NotLoggedIn):
    code = "wrong_code"
    message = (
        "The code is wrong or was already used. After 5 wrong tries, the account is locked for 15 minutes."
    )


async def open_challenge(
    db: AsyncSession, token: str | None, portal: Role, now: datetime
) -> tuple[LoginChallenge, User]:
    found = await lock_challenge(db, hash_token(token), portal, now) if token else None
    if found is None:
        raise NotLoggedIn(LOGIN_AGAIN)
    challenge, user = found
    if not user.is_active or user.role != portal or is_locked(user, now):
        raise NotLoggedIn(LOGIN_AGAIN)
    return challenge, user


async def count_wrong_code(db: AsyncSession, user: User, now: datetime, ip_address: str | None) -> None:
    if count_wrong_try(db, user, now, ip_address, "otp"):
        # Whoever did this already knew the password, so an admin should look at it.
        await raise_alert(
            db,
            f"otp_locked:{user.id}",
            "An admin account was locked after wrong OTP codes. Its password may be known to someone else.",
            {"user_id": str(user.id)},
        )
