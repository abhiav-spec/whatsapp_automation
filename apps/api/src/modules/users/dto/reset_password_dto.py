"""The new temporary password."""

from pydantic import BaseModel


class ResetPasswordDto(BaseModel):
    temporary_password: str  # shown only this once
