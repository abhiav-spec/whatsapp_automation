"""The new account and its first password."""

from pydantic import BaseModel

from modules.users.dto.user_dto import UserDto


class CreateUserDto(BaseModel):
    user: UserDto
    temporary_password: str  # shown only this once
