"""Small pieces the auth controllers share."""

from fastapi import Request, Response

from modules.auth.dto.get_current_user_dto import SessionDto
from modules.auth.services.complete_login_service import Client, IssuedLogin
from modules.auth.services.get_current_user_service import describe_login
from modules.auth.utils.session_util import set_login_cookies
from shared.config.settings import Settings
from shared.constants.roles import Role
from shared.middleware.rate_limit import client_ip


def get_client(request: Request) -> Client:
    return Client(client_ip(request), request.headers.get("user-agent"))


def finish_login(response: Response, settings: Settings, portal: Role, login: IssuedLogin) -> SessionDto:
    set_login_cookies(
        response, settings, portal, login.access_token, login.refresh_token, login.refresh_expires_at
    )
    return describe_login(login.user, settings)
