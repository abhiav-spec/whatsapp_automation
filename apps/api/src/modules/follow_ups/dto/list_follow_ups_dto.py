"""A customer who needs a person, with the last messages."""

from datetime import datetime
from typing import Self
from uuid import UUID

from pydantic import BaseModel

from shared.constants.consent import ConsentStatus
from shared.database.models.contact import Contact
from shared.database.models.follow_up import FollowUp, FollowUpStatus
from shared.database.models.inbound_message import InboundMessage


class CustomerMessageDto(BaseModel):
    type: str  # text, image, audio...
    text: str | None
    received_at: datetime
    our_reply: str | None


class FollowUpDto(BaseModel):
    id: UUID
    reason: str
    status: FollowUpStatus
    created_at: datetime
    contact_id: UUID
    customer_name: str | None
    customer_phone: str | None  # empty after erasing
    consent_status: ConsentStatus
    assigned_to: UUID | None
    assigned_to_name: str | None
    note: str | None
    closed_at: datetime | None
    messages: list[CustomerMessageDto]  # the newest first

    @classmethod
    def of(
        cls, follow_up: FollowUp, contact: Contact, staff_name: str | None, messages: list[InboundMessage]
    ) -> Self:
        same = ("id", "reason", "status", "created_at", "contact_id", "assigned_to", "note", "closed_at")
        return cls(
            **{name: getattr(follow_up, name) for name in same},
            customer_name=contact.name,
            customer_phone=contact.phone,
            consent_status=contact.consent_status,
            assigned_to_name=staff_name,
            messages=[
                CustomerMessageDto(
                    type=message.message_type,
                    text=message.body,
                    received_at=message.received_at,
                    our_reply=message.reply_text,
                )
                for message in messages
            ],
        )
