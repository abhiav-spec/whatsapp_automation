"""Addresses of this module."""

from fastapi import APIRouter, Depends

from modules.auth.controllers.change_password_controller import change_password_controller
from modules.auth.controllers.confirm_otp_controller import confirm_otp_controller
from modules.auth.controllers.get_current_user_controller import get_current_user_controller
from modules.auth.controllers.login_controller import login_controller
from modules.auth.controllers.logout_controller import logout_controller
from modules.auth.controllers.refresh_token_controller import refresh_token_controller
from modules.auth.controllers.setup_otp_controller import setup_otp_controller
from modules.auth.controllers.verify_otp_controller import verify_otp_controller
from modules.auth.dto.confirm_otp_dto import ConfirmOtpDto
from modules.auth.dto.get_current_user_dto import SessionDto
from modules.auth.dto.login_dto import LoginDto
from modules.auth.dto.setup_otp_dto import SetupOtpDto
from shared.middleware.rate_limit import limit_by_address
from shared.middleware.require_role import public

router = APIRouter(prefix="/auth", tags=["auth"])

anyone = Depends(public)
login_limit = Depends(limit_by_address("login", limit=10, seconds=60))
otp_limit = Depends(limit_by_address("otp", limit=10, seconds=60))
refresh_limit = Depends(limit_by_address("refresh", limit=60, seconds=60))


def post(path, controller, dto=None, *, rules=(), status=200):
    router.add_api_route(
        path, controller, methods=["POST"], response_model=dto, dependencies=list(rules), status_code=status
    )


post("/login", login_controller, LoginDto, rules=[anyone, login_limit])
post("/otp/setup", setup_otp_controller, SetupOtpDto, rules=[anyone, otp_limit])
post("/otp/confirm", confirm_otp_controller, ConfirmOtpDto, rules=[anyone, otp_limit])
post("/otp/verify", verify_otp_controller, SessionDto, rules=[anyone, otp_limit])
post("/refresh", refresh_token_controller, SessionDto, rules=[anyone, refresh_limit])
post("/logout", logout_controller, rules=[anyone], status=204)
post("/change-password", change_password_controller, status=204)
router.add_api_route("/me", get_current_user_controller, methods=["GET"], response_model=SessionDto)
