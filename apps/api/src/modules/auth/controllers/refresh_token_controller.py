"""POST /auth/refresh"""

from fastapi import Request, Response

from modules.auth.controllers.request_parts import finish_login, get_client
from modules.auth.dto.get_current_user_dto import SessionDto
from modules.auth.services.refresh_token_service import refresh_token
from shared.constants.cookies import refresh_cookie
from shared.database.session import Db
from shared.middleware.portal import AppSettings, Portal


async def refresh_token_controller(
    request: Request, response: Response, portal: Portal, settings: AppSettings, db: Db
) -> SessionDto:
    token = request.cookies.get(refresh_cookie(portal))
    login = await refresh_token(db, settings, portal, token, get_client(request))
    return finish_login(response, settings, portal, login)
