"""A customer's consent after the change."""

from datetime import datetime
from typing import Self
from uuid import UUID

from pydantic import BaseModel

from shared.constants.consent import ConsentStatus
from shared.database.models.contact import Contact


class ConsentDto(BaseModel):
    contact_id: UUID
    consent_status: ConsentStatus
    consented_at: datetime | None
    opted_out_at: datetime | None

    @classmethod
    def of(cls, contact: Contact) -> Self:
        return cls(
            contact_id=contact.id,
            consent_status=contact.consent_status,
            consented_at=contact.consented_at,
            opted_out_at=contact.opted_out_at,
        )
