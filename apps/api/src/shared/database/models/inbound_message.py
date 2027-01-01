"""inbound_messages. What customers wrote to us, and our automatic reply."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import Enum, FetchedValue, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from shared.database.models.base import Base, CreatedAt, UuidKey


class ReplyStatus(StrEnum):
    NONE = "none"
    SENDING = "sending"
    ACCEPTED = "accepted"
    FAILED = "failed"
    UNKNOWN = "unknown"


reply_status_type = Enum(
    ReplyStatus, name="reply_status", values_callable=lambda values: [v.value for v in values]
)


class InboundMessage(Base):
    __tablename__ = "inbound_messages"

    id: Mapped[UuidKey]
    wamid: Mapped[str]
    contact_id: Mapped[UUID | None] = mapped_column(ForeignKey("contacts.id"))  # empty when nobody matches
    from_phone: Mapped[str | None]
    from_user_id: Mapped[str | None]
    reply_to_message: Mapped[UUID | None] = mapped_column(ForeignKey("messages.id"))
    message_type: Mapped[str]
    body: Mapped[str | None]
    button_payload: Mapped[str | None]
    received_at: Mapped[datetime]
    rule_id: Mapped[UUID | None] = mapped_column(ForeignKey("auto_reply_rules.id"))
    reply_status: Mapped[ReplyStatus] = mapped_column(reply_status_type, server_default=FetchedValue())
    reply_text: Mapped[str | None]
    reply_wamid: Mapped[str | None]  # Meta's ID of our reply
    reply_error_code: Mapped[int | None]
    replied_at: Mapped[datetime | None]
    created_at: Mapped[CreatedAt]
