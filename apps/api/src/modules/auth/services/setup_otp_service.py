"""First login of an admin: create the secret for the authenticator app."""

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from modules.auth.repositories.otp_repository import get_otp, save_new_secret
from modules.auth.services.otp_challenge_service import open_challenge
from modules.auth.utils.otp_util import encrypt_secret, new_otp_secret, otp_uri
from shared.config.settings import Settings
from shared.constants.roles import Role
from shared.errors.app_errors import RuleBroken


@dataclass(frozen=True)
class OtpSetup:
    secret: str
    uri: str


async def setup_otp(
    db: AsyncSession, settings: Settings, portal: Role, challenge_token: str | None
) -> OtpSetup:
    async with db.begin():
        _, user = await open_challenge(db, challenge_token, portal, datetime.now(UTC))
        otp = await get_otp(db, user.id)
        if otp is not None and otp.confirmed_at is not None:
            raise RuleBroken("OTP is already set up for this account.", code="otp_already_set_up")
        secret = new_otp_secret()
        await save_new_secret(
            db, user.id, encrypt_secret(secret, settings.otp_encryption_key.get_secret_value())
        )
        return OtpSetup(secret, otp_uri(secret, user.email))
