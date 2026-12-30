"""A new name, or switching the account on or off."""

from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator

from shared.utils.text_types import Name


class UpdateUserInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def must_change_something(self) -> Self:
        if self.name is None and self.is_active is None:
            raise ValueError("Send a name or is_active.")
        return self
