"""For the campaigns module: how many customers can be messaged in 24 hours."""

from sqlalchemy.ext.asyncio import AsyncSession

from modules.whatsapp_account.repositories.get_account_status_repository import find_account

NEW_ACCOUNT_LIMIT = 250


async def get_daily_limit(db: AsyncSession, phone_number_id: str | None) -> int | None:
    """None means unlimited. The caller opens the transaction."""
    account = await find_account(db, phone_number_id) if phone_number_id else None
    if account is None:
        return NEW_ACCOUNT_LIMIT
    return None if account.is_unlimited else account.daily_limit


async def is_sending_paused(db: AsyncSession, phone_number_id: str) -> bool:
    account = await find_account(db, phone_number_id)
    return account is not None and account.sending_paused
