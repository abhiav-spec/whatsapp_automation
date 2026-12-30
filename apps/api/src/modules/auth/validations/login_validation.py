"""Email and password."""

from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, SecretStr

from modules.auth.constants.session_constants import MAX_PASSWORD_LENGTH
from shared.utils.text_types import Email


def _must_be_readable(password: SecretStr) -> SecretStr:
    """JSON can hold broken characters that cannot be hashed."""
    try:
        password.get_secret_value().encode()
    except UnicodeEncodeError:
        raise ValueError("The password has a character that cannot be used.") from None
    return password


Password = Annotated[
    SecretStr, Field(min_length=1, max_length=MAX_PASSWORD_LENGTH), AfterValidator(_must_be_readable)
]


class LoginInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Email
    password: Password
