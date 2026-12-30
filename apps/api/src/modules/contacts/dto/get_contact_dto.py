"""One customer with the consent history."""

from datetime import datetime

from pydantic import BaseModel

from modules.contacts.dto.contact_dto import ContactDto
from shared.constants.consent import ConsentAction


class ConsentHistoryDto(BaseModel):
    action: ConsentAction
    source: str
    proof_note: str | None
    recorded_by: str | None  # empty when the system did it
    occurred_at: datetime


class ContactDetailsDto(ContactDto):
    consent_history: list[ConsentHistoryDto]  # newest first
