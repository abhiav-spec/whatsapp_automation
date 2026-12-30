"""POST /auth/otp/verify"""

from fastapi import Request, Response

from modules.auth.controllers.request_parts import finish_login, get_client
from modules.auth.dto.get_current_user_dto import SessionDto
from modules.auth.services.verify_otp_service import verify_otp
from modules.auth.validations.otp_validation import VerifyOtpInput
from shared.constants.cookies import challenge_cookie
from shared.database.session import Db
from shared.middleware.portal import AppSettings, Portal


async def verify_otp_controller(
    body: VerifyOtpInput, request: Request, response: Response, portal: Portal, settings: AppSettings, db: Db
) -> SessionDto:
    token = request.cookies.get(challenge_cookie(portal))
    login = await verify_otp(db, settings, portal, token, body.code, get_client(request))
    return finish_login(response, settings, portal, login)
