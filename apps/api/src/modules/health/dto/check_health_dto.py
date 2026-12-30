"""Whether each part works."""

from typing import Literal

from pydantic import BaseModel


class HealthDto(BaseModel):
    status: Literal["ok", "problem"]
    database: Literal["ok", "problem"]
