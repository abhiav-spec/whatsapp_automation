"""PATCH /users/{id}"""

from uuid import UUID

from fastapi import Request

from modules.users.dto.user_dto import UserDto
from modules.users.services.update_user_service import update_user
from modules.users.validations.update_user_validation import UpdateUserInput
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AdminUser


async def update_user_controller(
    user_id: UUID, body: UpdateUserInput, request: Request, admin: AdminUser, db: Db
) -> UserDto:
    return UserDto.of(await update_user(db, admin, user_id, body, client_ip(request)))
