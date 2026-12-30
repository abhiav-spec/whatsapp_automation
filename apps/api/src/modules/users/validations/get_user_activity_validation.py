"""Which part of the history to show."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class UserActivityInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    before: Annotated[int, Field(ge=1, le=2**63 - 1)] | None = None  # next_before of the last page
    limit: Annotated[int, Field(ge=1, le=100)] = 50
