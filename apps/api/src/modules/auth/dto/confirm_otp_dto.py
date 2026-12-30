"""The finished login and the recovery codes, which are shown only this once."""

from pydantic import BaseModel

from modules.auth.dto.get_current_user_dto import SessionDto


class ConfirmOtpDto(BaseModel):
    session: SessionDto
    recovery_codes: list[str]
