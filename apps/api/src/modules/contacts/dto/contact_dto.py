"""One customer in a list. Never add the phone hash here."""

from collections.abc import Sequence
from datetime import datetime
from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from shared.constants.consent import ConsentStatus
from shared.database.models.contact import Contact, Tag


class ContactTagDto(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str


class ContactDto(BaseModel):
    id: UUID
    name: str | None
    phone: str
    consent_status: ConsentStatus
    consented_at: datetime | None
    opted_out_at: datetime | None
    last_interested_at: datetime | None
    created_at: datetime
    tags: list[ContactTagDto]

    @classmethod
    def of(cls, contact: Contact, tags: Sequence[Tag], **more) -> Self:
        fields = {name: getattr(contact, name) for name in ContactDto.model_fields if name != "tags"}
        return cls(**fields, tags=[ContactTagDto.model_validate(tag) for tag in tags], **more)
