"""inbound_messages. What customers wrote to us."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from shared.database.models.base import Base, CreatedAt, UuidKey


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
    created_at: Mapped[CreatedAt]
