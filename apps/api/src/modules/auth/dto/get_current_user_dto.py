"""Who is logged in. Login, refresh and OTP answers use it too."""

from uuid import UUID

from pydantic import BaseModel

from shared.constants.roles import Role


class UserDto(BaseModel):
    id: UUID
    name: str
    email: str
    role: Role


class SessionDto(BaseModel):
    user: UserDto
    must_change_password: bool
    csrf_token: str  # sent back in the X-CSRF-Token header
    access_token_seconds: int
