"""POST /auth/otp/confirm"""

from fastapi import Request, Response

from modules.auth.controllers.request_parts import finish_login, get_client
from modules.auth.dto.confirm_otp_dto import ConfirmOtpDto
from modules.auth.services.confirm_otp_service import confirm_otp
from modules.auth.validations.otp_validation import ConfirmOtpInput
from shared.constants.cookies import challenge_cookie
from shared.database.session import Db
from shared.middleware.portal import AppSettings, Portal


async def confirm_otp_controller(
    body: ConfirmOtpInput, request: Request, response: Response, portal: Portal, settings: AppSettings, db: Db
) -> ConfirmOtpDto:
    token = request.cookies.get(challenge_cookie(portal))
    login, codes = await confirm_otp(db, settings, portal, token, body.code, get_client(request))
    return ConfirmOtpDto(session=finish_login(response, settings, portal, login), recovery_codes=codes)
