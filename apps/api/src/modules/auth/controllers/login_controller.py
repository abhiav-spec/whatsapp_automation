"""POST /auth/login"""

from fastapi import Request, Response

from modules.auth.controllers.request_parts import finish_login, get_client
from modules.auth.dto.login_dto import LoginDto
from modules.auth.services.login_service import OtpNeeded, login
from modules.auth.utils.session_util import set_challenge_cookie
from modules.auth.validations.login_validation import LoginInput
from shared.database.session import Db
from shared.middleware.portal import AppSettings, Portal


async def login_controller(
    body: LoginInput, request: Request, response: Response, portal: Portal, settings: AppSettings, db: Db
) -> LoginDto:
    password = body.password.get_secret_value()
    result = await login(db, settings, portal, body.email, password, get_client(request))
    if isinstance(result, OtpNeeded):
        set_challenge_cookie(response, settings, portal, result.challenge_token)
        return LoginDto(next="set_up_otp" if result.first_time else "enter_otp")
    return LoginDto(next="logged_in", session=finish_login(response, settings, portal, result))
