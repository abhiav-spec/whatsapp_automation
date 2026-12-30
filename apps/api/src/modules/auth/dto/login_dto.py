"""What the portal should show next."""

from typing import Literal

from pydantic import BaseModel

from modules.auth.dto.get_current_user_dto import SessionDto


class LoginDto(BaseModel):
    next: Literal["logged_in", "enter_otp", "set_up_otp"]
    session: SessionDto | None = None
