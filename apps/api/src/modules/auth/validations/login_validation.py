"""Email and password."""

from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, SecretStr, StringConstraints

from modules.auth.constants.session_constants import MAX_PASSWORD_LENGTH

Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        max_length=254,
        pattern=r"^[^@\s\x00-\x1f]+@[^@\s\x00-\x1f]+\.[^@\s\x00-\x1f]+$",
    ),
    Field(examples=["name@example.com"]),
]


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
