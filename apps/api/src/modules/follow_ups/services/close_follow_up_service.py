"""The customer was helped. Automatic replies start again after this."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.follow_ups.repositories.close_follow_up_repository import lock_follow_up
from shared.constants.roles import Role
from shared.database.models.follow_up import FollowUpStatus
from shared.errors.app_errors import NotFound, RuleBroken
from shared.middleware.authenticate import CurrentUser
from shared.utils.time_util import now


async def close_follow_up(
    db: AsyncSession, user: CurrentUser, follow_up_id: UUID, note: str, ip: str | None
) -> None:
    async with db.begin():
        follow_up = await lock_follow_up(db, follow_up_id)
        if follow_up is None or (user.role is not Role.ADMIN and follow_up.assigned_to != user.id):
            raise NotFound("This follow-up does not exist.")
        if follow_up.status is FollowUpStatus.CLOSED:
            raise RuleBroken("This follow-up is closed already.", code="already_closed")
        follow_up.status, follow_up.note = FollowUpStatus.CLOSED, note
        follow_up.closed_by, follow_up.closed_at = user.id, now()
        write_audit_log(
            db,
            AuditAction.FOLLOW_UP_CLOSED,
            user_id=user.id,
            record_type="follow_up",
            record_id=follow_up_id,
            ip_address=ip,
        )
