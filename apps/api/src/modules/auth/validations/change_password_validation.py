"""The current password and the new one."""

from pydantic import BaseModel, ConfigDict

from modules.auth.validations.login_validation import Password


class ChangePasswordInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: Password
    new_password: Password
