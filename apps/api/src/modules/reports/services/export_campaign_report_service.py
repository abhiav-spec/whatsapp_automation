"""The result for each customer as a CSV file. Staff can export only their own campaigns."""

import asyncio
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.campaigns.services.find_campaign_service import find_own_campaign
from modules.reports.repositories.get_campaign_report_repository import list_messages
from modules.reports.utils.error_text_util import error_text
from shared.database.models.message import MessageStatus
from shared.middleware.authenticate import CurrentUser
from shared.utils.csv_util import make_csv
from shared.utils.time_util import indian_time

HEADER = ("name", "phone", "status", "reason", "sent at", "delivered at", "read at")


async def export_campaign_report(
    db: AsyncSession, user: CurrentUser, campaign_id: UUID, ip: str | None
) -> bytes:
    async with db.begin():
        await find_own_campaign(db, user, campaign_id)
        messages = await list_messages(db, campaign_id)
        write_audit_log(
            db,
            AuditAction.REPORT_EXPORTED,
            user_id=user.id,
            record_type="campaign",
            record_id=campaign_id,
            ip_address=ip,
            details={"count": len(messages)},
        )
    rows = [
        (
            message.name,
            message.phone,
            message.status.value,
            _reason(message.status, message.skip_reason, message.error_code),
            indian_time(message.send_started_at),
            indian_time(message.delivered_at),
            indian_time(message.read_at),
        )
        for message in messages
    ]
    return await asyncio.to_thread(make_csv, HEADER, rows)


def _reason(status: MessageStatus, skip_reason: str | None, error_code: int | None) -> str | None:
    """An error of an earlier try does not matter when the message went out after all."""
    if status is MessageStatus.FAILED:
        return error_text(error_code)
    return skip_reason if status is MessageStatus.SKIPPED else None
