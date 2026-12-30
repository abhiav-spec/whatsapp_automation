"""POST /auth/logout"""

from fastapi import Request, Response

from modules.auth.controllers.request_parts import Db
from modules.auth.services.logout_service import logout
from modules.auth.utils.session_util import clear_login_cookies
from shared.constants.cookies import access_cookie, refresh_cookie
from shared.middleware.portal import AppSettings, Portal
from shared.middleware.rate_limit import client_ip


async def logout_controller(
    request: Request, response: Response, portal: Portal, settings: AppSettings, db: Db
) -> None:
    access = request.cookies.get(access_cookie(portal))
    refresh = request.cookies.get(refresh_cookie(portal))
    await logout(db, settings, portal, access, refresh, client_ip(request))
    clear_login_cookies(response, settings, portal)
