"""Check the email and password."""

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from modules.auth.constants.session_constants import CHALLENGE_LIFETIME
from modules.auth.repositories.login_repository import add_challenge, lock_user_by_email
from modules.auth.repositories.otp_repository import get_otp
from modules.auth.services.complete_login_service import Client, IssuedLogin, complete_login
from modules.auth.services.lock_account_service import count_wrong_try, is_locked
from modules.auth.utils.password_util import hash_password, needs_new_hash, password_matches
from shared.config.settings import Settings
from shared.constants.roles import Role
from shared.database.models.user import LoginChallenge
from shared.errors.app_errors import NotLoggedIn
from shared.utils.token_util import hash_token, new_token

# One answer for every failure. It must not show which part was wrong.
WRONG_LOGIN = "Email or password is wrong. After 5 wrong tries, an account is locked for 15 minutes."


@dataclass(frozen=True)
class OtpNeeded:
    challenge_token: str
    first_time: bool


async def login(
    db: AsyncSession, settings: Settings, portal: Role, email: str, password: str, client: Client
) -> IssuedLogin | OtpNeeded:
    result: IssuedLogin | OtpNeeded | None = None
    async with db.begin():
        user = await lock_user_by_email(db, email)
        correct = await password_matches(user.password_hash if user else None, password)
        now = datetime.now(UTC)
        if user is not None and not is_locked(user, now):
            if not correct:
                count_wrong_try(db, user, now, client.ip_address, "password")
            elif user.is_active and user.role == portal:
                if needs_new_hash(user.password_hash):
                    user.password_hash = await hash_password(password)
                if user.role is Role.ADMIN:
                    # The count of wrong tries is kept until the OTP code is correct too.
                    result = await _ask_for_otp(db, user.id, portal, now)
                else:
                    result = await complete_login(db, settings, user, portal, client, now)
    if result is None:  # raised after the count of wrong tries is saved
        raise NotLoggedIn(WRONG_LOGIN, code="wrong_login")
    return result


async def _ask_for_otp(db: AsyncSession, user_id, portal: Role, now: datetime) -> OtpNeeded:
    otp = await get_otp(db, user_id)
    token = new_token()
    challenge = LoginChallenge(
        user_id=user_id, portal=portal, token_hash=hash_token(token), expires_at=now + CHALLENGE_LIFETIME
    )
    add_challenge(db, challenge)
    return OtpNeeded(token, first_time=otp is None or otp.confirmed_at is None)
