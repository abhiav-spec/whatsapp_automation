"""GET /auth/me"""

from typing import Annotated

from fastapi import Depends

from modules.auth.dto.get_current_user_dto import SessionDto
from modules.auth.services.get_current_user_service import describe_login
from shared.constants.roles import Role
from shared.middleware.authenticate import CurrentUser
from shared.middleware.portal import AppSettings
from shared.middleware.require_role import require_role

AnyUser = Annotated[CurrentUser, Depends(require_role(Role.ADMIN, Role.STAFF, allow_temporary_password=True))]


async def get_current_user_controller(user: AnyUser, settings: AppSettings) -> SessionDto:
    return describe_login(user, settings)
