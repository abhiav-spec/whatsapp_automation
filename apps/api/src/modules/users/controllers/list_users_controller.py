"""GET /users"""

from typing import Annotated

from fastapi import Query

from modules.users.dto.user_dto import UserDto
from modules.users.services.list_users_service import list_users
from modules.users.validations.list_users_validation import ListUsersInput
from shared.database.session import Db
from shared.dto.page_dto import PageDto
from shared.middleware.require_role import AdminUser


async def list_users_controller(
    filters: Annotated[ListUsersInput, Query()], _admin: AdminUser, db: Db
) -> PageDto[UserDto]:
    users, total = await list_users(db, filters)
    items = [UserDto.of(user) for user in users]
    return PageDto(items=items, total=total, page=filters.page, page_size=filters.page_size)
