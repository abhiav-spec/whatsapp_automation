"""Save who did what with a campaign."""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from shared.database.models.campaign import Campaign
from shared.middleware.authenticate import CurrentUser


def log_campaign(
    db: AsyncSession,
    action: AuditAction,
    user: CurrentUser,
    campaign: Campaign,
    ip_address: str | None,
    details: dict[str, Any] | None = None,
) -> None:
    write_audit_log(
        db,
        action,
        user_id=user.id,
        record_type="campaign",
        record_id=campaign.id,
        ip_address=ip_address,
        details=details,
    )
