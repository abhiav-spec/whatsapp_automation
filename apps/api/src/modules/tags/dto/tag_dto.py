"""One tag, and how many customers have it."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class TagDto(BaseModel):
    id: UUID
    name: str
    contact_count: int
    created_at: datetime
