"""POST /users"""

from fastapi import Request

from modules.users.dto.create_user_dto import CreateUserDto
from modules.users.dto.user_dto import UserDto
from modules.users.services.create_user_service import create_user
from modules.users.validations.create_user_validation import CreateUserInput
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AdminUser


async def create_user_controller(
    body: CreateUserInput, request: Request, admin: AdminUser, db: Db
) -> CreateUserDto:
    user, password = await create_user(db, admin, body, client_ip(request))
    return CreateUserDto(user=UserDto.of(user), temporary_password=password)
