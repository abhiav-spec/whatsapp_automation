"""What a user did, newest first."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class ActionDto(BaseModel):
    id: int
    action: str
    record_type: str | None
    record_id: str | None
    details: dict[str, Any]
    ip_address: str | None
    created_at: datetime


class UserActivityDto(BaseModel):
    items: list[ActionDto]
    next_before: int | None  # send it as `before` for the next page; empty at the end
