"""POST /users/{id}/reset-password"""

from uuid import UUID

from fastapi import Request

from modules.users.dto.reset_password_dto import ResetPasswordDto
from modules.users.services.reset_password_service import reset_password
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AdminUser


async def reset_password_controller(
    user_id: UUID, request: Request, admin: AdminUser, db: Db
) -> ResetPasswordDto:
    password = await reset_password(db, admin, user_id, client_ip(request))
    return ResetPasswordDto(temporary_password=password)
