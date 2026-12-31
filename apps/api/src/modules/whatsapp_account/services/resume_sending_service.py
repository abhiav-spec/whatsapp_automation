"""Start sending again, after Meta says that the number can be used."""

from sqlalchemy.ext.asyncio import AsyncSession

from modules.alerts.services.clear_alerts_service import clear_alerts
from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.whatsapp_account.dto.get_account_status_dto import AccountStatusDto
from modules.whatsapp_account.repositories.get_account_status_repository import find_account
from modules.whatsapp_account.repositories.lock_account_repository import lock_account
from modules.whatsapp_account.services.get_account_status_service import describe
from modules.whatsapp_account.services.refresh_account_service import save_failure, save_number
from shared.errors.app_errors import NotAvailable, RuleBroken
from shared.middleware.authenticate import CurrentUser
from shared.whatsapp.client import Refused, WhatsAppClient, WhatsAppError
from shared.whatsapp.error_codes import PauseReason


async def resume_sending(
    db: AsyncSession, admin: CurrentUser, whatsapp: WhatsAppClient | None, ip_address: str | None
) -> AccountStatusDto:
    if whatsapp is None:
        raise RuleBroken("WhatsApp is not set up yet.", code="whatsapp_not_set_up")
    async with db.begin():
        account = await find_account(db, whatsapp.phone_number_id)
        if account is None:
            return AccountStatusDto(connection="not_checked")
        if not account.sending_paused:
            return describe(account)
        paused_at = account.paused_at
    try:
        number = await whatsapp.get_phone_number()
    except WhatsAppError as error:
        await save_failure(db, whatsapp, error)
        if isinstance(error, Refused):
            raise RuleBroken("Meta still refuses this account. Fix it first.", code="still_blocked") from None
        raise NotAvailable("Meta did not answer. Please try again.", code="whatsapp_no_answer") from None
    async with db.begin():
        account = await lock_account(db, whatsapp.phone_number_id)
        save_number(account, number)
        if account.sending_paused:
            if account.paused_at != paused_at:  # a new problem came up while Meta was answering
                raise RuleBroken("Sending was stopped again just now.", code="paused_again")
            write_audit_log(
                db,
                AuditAction.SENDING_RESUMED,
                user_id=admin.id,
                record_type="whatsapp_account",
                ip_address=ip_address,
                details={"reason": account.pause_reason},
            )
            account.sending_paused, account.pause_reason, account.paused_at = False, None, None
            await clear_alerts(db, [reason.value for reason in PauseReason], admin.id)
    return describe(account)
