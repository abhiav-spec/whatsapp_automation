"""Stop all sending after a serious error. The caller opens the transaction."""

from sqlalchemy.ext.asyncio import AsyncSession

from modules.alerts.services.raise_alert_service import raise_alert
from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.whatsapp_account.constants.account_constants import PAUSE_MESSAGES
from modules.whatsapp_account.repositories.lock_account_repository import lock_account
from shared.utils.time_util import now
from shared.whatsapp.error_codes import PauseReason


async def pause_all_sending(db: AsyncSession, phone_number_id: str, reason: PauseReason) -> None:
    """Pausing again for the same reason changes nothing. A new reason replaces the old one."""
    account = await lock_account(db, phone_number_id)
    if account.pause_reason == reason:
        return
    account.sending_paused, account.pause_reason, account.paused_at = True, reason.value, now()
    await raise_alert(db, reason.value, PAUSE_MESSAGES[reason])
    write_audit_log(
        db,
        AuditAction.SENDING_PAUSED,
        user_id=None,
        record_type="whatsapp_account",
        details={"reason": reason.value},
    )
