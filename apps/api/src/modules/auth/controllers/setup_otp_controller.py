"""POST /auth/otp/setup"""

from fastapi import Request

from modules.auth.controllers.request_parts import Db
from modules.auth.dto.setup_otp_dto import SetupOtpDto
from modules.auth.services.setup_otp_service import setup_otp
from shared.constants.cookies import challenge_cookie
from shared.middleware.portal import AppSettings, Portal


async def setup_otp_controller(
    request: Request, portal: Portal, settings: AppSettings, db: Db
) -> SetupOtpDto:
    result = await setup_otp(db, settings, portal, request.cookies.get(challenge_cookie(portal)))
    return SetupOtpDto(secret=result.secret, uri=result.uri)
