"""Prove the authenticator app works, give recovery codes and finish the login."""

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.auth.constants.session_constants import RECOVERY_CODE_COUNT
from modules.auth.repositories.otp_repository import get_otp, replace_recovery_codes
from modules.auth.services.complete_login_service import Client, IssuedLogin, complete_login
from modules.auth.services.otp_challenge_service import WrongCode, count_wrong_code, open_challenge
from modules.auth.utils.otp_util import (
    clean_code,
    decrypt_secret,
    hash_recovery_code,
    matching_step,
    new_recovery_code,
)
from shared.config.settings import Settings
from shared.constants.roles import Role
from shared.errors.app_errors import RuleBroken


async def confirm_otp(
    db: AsyncSession, settings: Settings, portal: Role, challenge_token: str | None, code: str, client: Client
) -> tuple[IssuedLogin, list[str]]:
    result = None
    async with db.begin():
        now = datetime.now(UTC)
        challenge, user = await open_challenge(db, challenge_token, portal, now)
        otp = await get_otp(db, user.id)
        if otp is None or otp.confirmed_at is not None:
            raise RuleBroken("Start the OTP setup first.", code="otp_setup_not_started")
        secret = decrypt_secret(otp.secret_encrypted, settings.otp_encryption_key.get_secret_value())
        step = matching_step(secret, clean_code(code), otp.last_used_step)
        if step is None:
            await count_wrong_code(db, user, now, client.ip_address)
        else:
            otp.confirmed_at = now
            otp.last_used_step = step
            challenge.used_at = now
            codes = [new_recovery_code() for _ in range(RECOVERY_CODE_COUNT)]
            await replace_recovery_codes(db, user.id, [hash_recovery_code(c) for c in codes])
            write_audit_log(
                db,
                AuditAction.OTP_SET_UP,
                user_id=user.id,
                record_type="user",
                record_id=user.id,
                ip_address=client.ip_address,
            )
            result = await complete_login(db, settings, user, portal, client, now), codes
    if result is None:  # raised after the wrong try is saved
        raise WrongCode
    return result
