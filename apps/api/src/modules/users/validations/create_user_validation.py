"""The new user's name and email."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from shared.constants.roles import Role
from shared.utils.text_types import Email, Name


class CreateUserInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    email: Email
    role: Literal[Role.STAFF] = Role.STAFF  # write `role: Role` to let admins create admins
