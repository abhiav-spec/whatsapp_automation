"""Finish an admin's login with a code from the app, or one recovery code."""

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.auth.repositories.otp_repository import count_recovery_codes, get_otp, use_recovery_code
from modules.auth.services.complete_login_service import Client, IssuedLogin, complete_login
from modules.auth.services.otp_challenge_service import WrongCode, count_wrong_code, open_challenge
from modules.auth.utils.otp_util import DIGITS, clean_code, decrypt_secret, hash_recovery_code, matching_step
from shared.config.settings import Settings
from shared.constants.roles import Role
from shared.database.models.user import User, UserOtp
from shared.errors.app_errors import RuleBroken


async def verify_otp(
    db: AsyncSession, settings: Settings, portal: Role, challenge_token: str | None, code: str, client: Client
) -> IssuedLogin:
    result = None
    async with db.begin():
        now = datetime.now(UTC)
        challenge, user = await open_challenge(db, challenge_token, portal, now)
        otp = await get_otp(db, user.id)
        if otp is None or otp.confirmed_at is None:
            raise RuleBroken("Set up OTP first.", code="otp_setup_needed")
        if await _code_is_correct(db, settings, user, otp, clean_code(code), client, now):
            challenge.used_at = now
            result = await complete_login(db, settings, user, portal, client, now)
        else:
            await count_wrong_code(db, user, now, client.ip_address)
    if result is None:  # raised after the wrong try is saved
        raise WrongCode
    return result


async def _code_is_correct(
    db: AsyncSession, settings: Settings, user: User, otp: UserOtp, code: str, client: Client, now: datetime
) -> bool:
    if len(code) == DIGITS:
        secret = decrypt_secret(otp.secret_encrypted, settings.otp_encryption_key.get_secret_value())
        step = matching_step(secret, code, otp.last_used_step)
        if step is None:
            return False
        otp.last_used_step = step
        return True
    if not await use_recovery_code(db, user.id, hash_recovery_code(code), now):
        return False
    write_audit_log(
        db,
        AuditAction.RECOVERY_CODE_USED,
        user_id=user.id,
        record_type="user",
        record_id=user.id,
        ip_address=client.ip_address,
        details={"codes_left": await count_recovery_codes(db, user.id)},
    )
    return True
