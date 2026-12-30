"""One account, as admins see it. Never add the password hash here."""

from datetime import datetime
from typing import Self
from uuid import UUID

from pydantic import BaseModel

from shared.constants.roles import Role
from shared.database.models.user import User


class UserDto(BaseModel):
    id: UUID
    name: str
    email: str
    role: Role
    is_active: bool
    must_change_password: bool
    locked_until: datetime | None
    last_login_at: datetime | None
    created_at: datetime

    @classmethod
    def of(cls, user: User) -> Self:
        return cls.model_validate(user, from_attributes=True)
