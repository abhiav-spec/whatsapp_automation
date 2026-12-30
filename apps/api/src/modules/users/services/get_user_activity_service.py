"""What one user did."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.services.list_user_actions_service import list_user_actions
from modules.users.repositories.find_user_repository import user_exists
from modules.users.validations.get_user_activity_validation import UserActivityInput
from shared.database.models.audit_log import AuditLog
from shared.errors.app_errors import NotFound


async def get_user_activity(
    db: AsyncSession, user_id: UUID, part: UserActivityInput
) -> tuple[Sequence[AuditLog], int | None]:
    async with db.begin():
        if not await user_exists(db, user_id):
            raise NotFound("This account does not exist.")
        return await list_user_actions(db, user_id, part.before, part.limit)
