"""POST /auth/change-password"""

from fastapi import Request

from modules.auth.controllers.get_current_user_controller import AnyUser
from modules.auth.controllers.request_parts import Db
from modules.auth.services.change_password_service import change_password
from modules.auth.validations.change_password_validation import ChangePasswordInput
from shared.middleware.rate_limit import client_ip


async def change_password_controller(
    body: ChangePasswordInput, request: Request, user: AnyUser, db: Db
) -> None:
    request.app.state.rate_limiter.check(f"change-password:{user.id}", limit=5, seconds=900)
    old, new = body.current_password.get_secret_value(), body.new_password.get_secret_value()
    await change_password(db, user, old, new, client_ip(request))
