"""What a handler found out."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class Outcome:
    contact_id: UUID | None = None  # the event is deleted when this customer is erased
    was_erased: bool = False  # the customer is erased already, so the event must go at once
