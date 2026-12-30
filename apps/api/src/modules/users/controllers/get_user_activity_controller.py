"""GET /users/{id}/activity"""

from typing import Annotated
from uuid import UUID

from fastapi import Query

from modules.users.dto.get_user_activity_dto import ActionDto, UserActivityDto
from modules.users.services.get_user_activity_service import get_user_activity
from modules.users.validations.get_user_activity_validation import UserActivityInput
from shared.database.session import Db
from shared.middleware.require_role import AdminUser


async def get_user_activity_controller(
    user_id: UUID, part: Annotated[UserActivityInput, Query()], _admin: AdminUser, db: Db
) -> UserActivityDto:
    rows, next_before = await get_user_activity(db, user_id, part)
    items = [
        ActionDto(
            id=row.id,
            action=row.action,
            record_type=row.record_type,
            record_id=row.record_id,
            details=row.details,
            ip_address=str(row.ip_address) if row.ip_address else None,
            created_at=row.created_at,
        )
        for row in rows
    ]
    return UserActivityDto(items=items, next_before=next_before)
