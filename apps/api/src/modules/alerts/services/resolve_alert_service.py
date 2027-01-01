"""An admin says that a problem is solved. If it comes back, a new alert opens."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.alerts.repositories.resolve_alert_repository import lock_alert
from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.whatsapp_account.services.get_daily_limit_service import is_sending_paused
from shared.config.settings import Settings
from shared.database.models.alert import Alert
from shared.errors.app_errors import NotFound, RuleBroken
from shared.middleware.authenticate import CurrentUser
from shared.utils.time_util import now
from shared.whatsapp.error_codes import PauseReason


async def resolve_alert(
    db: AsyncSession, settings: Settings, admin: CurrentUser, alert_id: UUID, ip: str | None
) -> Alert:
    async with db.begin():
        alert = await lock_alert(db, alert_id)
        if alert is None:
            raise NotFound("This alert does not exist.")
        if alert.resolved_at is not None:
            raise RuleBroken("This alert is solved already.", code="already_resolved")
        if alert.alert_key in set(PauseReason) and await _is_paused(db, settings):
            # Without the alert, nobody would see why no message goes out.
            raise RuleBroken("Sending is still paused. Start it again first.", code="sending_still_paused")
        alert.resolved_at, alert.resolved_by = now(), admin.id
        write_audit_log(
            db,
            AuditAction.ALERT_RESOLVED,
            user_id=admin.id,
            record_type="alert",
            record_id=alert.id,
            ip_address=ip,
            details={"key": alert.alert_key},
        )
    return alert


async def _is_paused(db: AsyncSession, settings: Settings) -> bool:
    number = settings.whatsapp_phone_number_id
    return number is not None and await is_sending_paused(db, number)
