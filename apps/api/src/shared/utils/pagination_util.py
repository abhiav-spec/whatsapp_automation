"""Page number and size, for every list."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class PageInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: Annotated[int, Field(ge=1, le=10_000)] = 1
    page_size: Annotated[int, Field(ge=1, le=100)] = 25

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size
