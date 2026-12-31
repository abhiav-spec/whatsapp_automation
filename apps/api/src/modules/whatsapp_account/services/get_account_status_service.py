"""Show the saved account. It never waits for Meta."""

from sqlalchemy.ext.asyncio import AsyncSession

from modules.whatsapp_account.constants.account_constants import OLD_AFTER
from modules.whatsapp_account.dto.get_account_status_dto import AccountStatusDto, Connection
from modules.whatsapp_account.repositories.get_account_status_repository import find_account
from shared.config.settings import Settings
from shared.database.models.whatsapp_account import WhatsAppAccount
from shared.utils.time_util import now


async def get_account_status(db: AsyncSession, settings: Settings) -> AccountStatusDto:
    if missing := settings.missing_whatsapp_settings:
        return AccountStatusDto(connection="not_set_up", missing_settings=missing)
    async with db.begin():
        account = await find_account(db, settings.whatsapp_phone_number_id)
    return describe(account) if account else AccountStatusDto(connection="not_checked")


def describe(account: WhatsAppAccount) -> AccountStatusDto:
    return AccountStatusDto(
        connection=_connection(account),
        check_error=account.check_error,
        checked_at=account.checked_at,
        display_phone=account.display_phone,
        number_status=account.number_status,
        quality_rating=account.quality_rating,
        daily_limit=None if account.is_unlimited else account.daily_limit,
        is_unlimited=account.is_unlimited,
        sending_paused=account.sending_paused,
        pause_reason=account.pause_reason,
        paused_at=account.paused_at,
    )


def _connection(account: WhatsAppAccount) -> Connection:
    if account.check_error:
        return "failing"
    if account.checked_at is None:
        return "not_checked"
    return "old" if now() - account.checked_at > OLD_AFTER else "working"
