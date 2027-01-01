"""How far back."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class DashboardInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    days: Annotated[int, Field(ge=1, le=90)] = 30  # 1 is only today
