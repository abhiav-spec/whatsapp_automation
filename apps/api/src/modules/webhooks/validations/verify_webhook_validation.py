"""Meta's setup check."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints


class VerifyWebhookInput(BaseModel):
    mode: Literal["subscribe"] = Field(alias="hub.mode")
    token: Annotated[str, StringConstraints(max_length=200)] = Field(alias="hub.verify_token")
    challenge: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_.-]{1,200}$")] = Field(
        alias="hub.challenge"
    )
