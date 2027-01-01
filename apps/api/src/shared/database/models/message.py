"""messages. This table is also the sending queue."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import Enum, FetchedValue, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from shared.database.models.base import Base, CreatedAt, UuidKey


class MessageStatus(StrEnum):
    QUEUED = "queued"
    SENDING = "sending"
    ACCEPTED = "accepted"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"
    SKIPPED = "skipped"
    UNKNOWN = "unknown"


message_status_type = Enum(
    MessageStatus, name="message_status", values_callable=lambda values: [v.value for v in values]
)


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[UuidKey]
    campaign_id: Mapped[UUID] = mapped_column(ForeignKey("campaigns.id"))
    contact_id: Mapped[UUID] = mapped_column(ForeignKey("contacts.id"))
    is_test: Mapped[bool] = mapped_column(default=False)
    variables: Mapped[dict[str, str]] = mapped_column(JSONB)
    status: Mapped[MessageStatus] = mapped_column(message_status_type, default=MessageStatus.QUEUED)
    wamid: Mapped[str | None]  # Meta's message ID
    attempts: Mapped[int] = mapped_column(server_default=FetchedValue())  # set by the database
    next_attempt_at: Mapped[datetime] = mapped_column(server_default=FetchedValue())
    published_at: Mapped[datetime | None]  # when the dispatcher gave it to RabbitMQ
    skip_reason: Mapped[str | None]
    error_code: Mapped[int | None]
    send_started_at: Mapped[datetime | None]  # set by the database
    accepted_at: Mapped[datetime | None]
    sent_at: Mapped[datetime | None]
    delivered_at: Mapped[datetime | None]
    read_at: Mapped[datetime | None]
    failed_at: Mapped[datetime | None]
    created_at: Mapped[CreatedAt]
