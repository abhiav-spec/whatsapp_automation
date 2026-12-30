"""OTP secrets, recovery codes and logins waiting for a code."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from shared.constants.roles import Role
from shared.database.models.user import LoginChallenge, RecoveryCode, User, UserOtp


async def lock_challenge(
    db: AsyncSession, token_hash: bytes, portal: Role, now: datetime
) -> tuple[LoginChallenge, User] | None:
    challenge = await db.scalar(
        select(LoginChallenge)
        .where(
            LoginChallenge.token_hash == token_hash,
            LoginChallenge.portal == portal,
            LoginChallenge.used_at.is_(None),
            LoginChallenge.expires_at > now,
        )
        .with_for_update()
    )
    if challenge is None:
        return None
    user = await db.scalar(select(User).where(User.id == challenge.user_id).with_for_update(key_share=True))
    return challenge, user


async def get_otp(db: AsyncSession, user_id: UUID) -> UserOtp | None:
    return await db.get(UserOtp, user_id)


async def save_new_secret(db: AsyncSession, user_id: UUID, secret_encrypted: bytes) -> None:
    row = insert(UserOtp).values(user_id=user_id, secret_encrypted=secret_encrypted)
    await db.execute(
        row.on_conflict_do_update(
            index_elements=[UserOtp.user_id],
            set_={"secret_encrypted": secret_encrypted, "last_used_step": None},
            where=UserOtp.confirmed_at.is_(None),
        )
    )


async def replace_recovery_codes(db: AsyncSession, user_id: UUID, hashes: list[bytes]) -> None:
    await db.execute(delete(RecoveryCode).where(RecoveryCode.user_id == user_id))
    db.add_all(RecoveryCode(user_id=user_id, code_hash=code_hash) for code_hash in hashes)


async def use_recovery_code(db: AsyncSession, user_id: UUID, code_hash: bytes, now: datetime) -> bool:
    used = await db.scalar(
        update(RecoveryCode)
        .where(
            RecoveryCode.user_id == user_id,
            RecoveryCode.code_hash == code_hash,
            RecoveryCode.used_at.is_(None),
        )
        .values(used_at=now)
        .returning(RecoveryCode.id)
    )
    return used is not None


async def count_recovery_codes(db: AsyncSession, user_id: UUID) -> int:
    query = select(func.count()).where(RecoveryCode.user_id == user_id, RecoveryCode.used_at.is_(None))
    return await db.scalar(query) or 0


async def delete_otp(db: AsyncSession, user_id: UUID) -> None:
    await db.execute(delete(UserOtp).where(UserOtp.user_id == user_id))
    await db.execute(delete(RecoveryCode).where(RecoveryCode.user_id == user_id))
