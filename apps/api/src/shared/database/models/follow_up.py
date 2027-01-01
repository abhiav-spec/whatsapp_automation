"""follow_ups. Customers who need a person."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import Enum, FetchedValue, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from shared.database.models.base import Base, CreatedAt, UuidKey


class FollowUpStatus(StrEnum):
    OPEN = "open"
    CLOSED = "closed"


follow_up_status_type = Enum(
    FollowUpStatus, name="follow_up_status", values_callable=lambda values: [v.value for v in values]
)


class FollowUp(Base):
    __tablename__ = "follow_ups"

    id: Mapped[UuidKey]
    contact_id: Mapped[UUID] = mapped_column(ForeignKey("contacts.id"))
    inbound_message_id: Mapped[UUID | None] = mapped_column(ForeignKey("inbound_messages.id"))
    assigned_to: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))  # empty: admins pick it up
    reason: Mapped[str]
    status: Mapped[FollowUpStatus] = mapped_column(follow_up_status_type, server_default=FetchedValue())
    note: Mapped[str | None]
    closed_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    closed_at: Mapped[datetime | None]
    created_at: Mapped[CreatedAt]
