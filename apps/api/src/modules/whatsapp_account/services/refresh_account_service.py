"""Ask Meta about our number and save the answer."""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from modules.whatsapp_account.constants.account_constants import NO_ANSWER, REFUSED
from modules.whatsapp_account.repositories.lock_account_repository import lock_account
from modules.whatsapp_account.services.emergency_pause_service import pause_all_sending
from shared.database.models.whatsapp_account import WhatsAppAccount
from shared.utils.time_util import now
from shared.whatsapp.client import PhoneNumber, Refused, WhatsAppClient, WhatsAppError
from shared.whatsapp.error_codes import pause_reason

log = logging.getLogger("whatsapp")


async def refresh_account(db: AsyncSession, whatsapp: WhatsAppClient) -> bool:
    """Return True if Meta answered. A check that works never starts paused sending again."""
    try:
        number = await whatsapp.get_phone_number()  # before the transaction, so nothing is locked meanwhile
    except WhatsAppError as error:
        await save_failure(db, whatsapp, error)
        return False
    async with db.begin():
        save_number(await lock_account(db, whatsapp.phone_number_id), number)
    return True


def save_number(account: WhatsAppAccount, number: PhoneNumber) -> None:
    account.checked_at, account.check_error = now(), None
    account.display_phone = number.display_phone or account.display_phone
    account.quality_rating, account.number_status = number.quality_rating, number.status
    if number.is_unlimited:
        account.is_unlimited = True
    elif number.daily_limit:
        account.is_unlimited, account.daily_limit = False, number.daily_limit
    else:
        log.warning("Meta sent no usable daily limit. The saved limit stays.")


async def save_failure(db: AsyncSession, whatsapp: WhatsAppClient, error: WhatsAppError) -> None:
    """The last good values stay. Sending stops only if every message would fail."""
    log.warning("The check with Meta failed: %s", error)
    reason = pause_reason(error.code) if isinstance(error, Refused) else None
    async with db.begin():
        account = await lock_account(db, whatsapp.phone_number_id)
        account.check_error = reason.value if reason else REFUSED if isinstance(error, Refused) else NO_ANSWER
        await db.flush()
        if reason:
            await pause_all_sending(db, whatsapp.phone_number_id, reason)
