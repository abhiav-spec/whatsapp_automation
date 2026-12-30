"""A 6-digit code, or a recovery code where one is allowed."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class ConfirmOtpInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: Annotated[str, Field(pattern=r"^\s*[0-9]{3}\s?[0-9]{3}\s*$")]


class VerifyOtpInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: Annotated[str, Field(min_length=6, max_length=30)]
