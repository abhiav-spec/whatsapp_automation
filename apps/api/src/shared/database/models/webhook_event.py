"""webhook_events. What Meta sent, kept for 30 days."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import BigInteger, FetchedValue, ForeignKey, Identity
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from shared.database.models.base import Base


class WebhookEvent(Base):
    __tablename__ = "webhook_events"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    event_key: Mapped[str]
    field: Mapped[str]
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    contact_id: Mapped[UUID | None] = mapped_column(ForeignKey("contacts.id"))
    attempts: Mapped[int] = mapped_column(server_default=FetchedValue())  # faults, not tries
    last_error: Mapped[str | None]
    received_at: Mapped[datetime] = mapped_column(server_default=FetchedValue())
    published_at: Mapped[datetime | None]
    processed_at: Mapped[datetime | None]
