"""Filters shared by the list and the export."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict

from shared.constants.consent import ConsentStatus
from shared.utils.text_types import SearchText


class ContactFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    search: SearchText = ""  # part of a name or number
    tag_id: UUID | None = None
    consent_status: ConsentStatus | None = None
