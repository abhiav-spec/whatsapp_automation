"""Changes to a draft."""

from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, model_validator

from modules.campaigns.validations.campaign_input import Audience, Variables
from shared.utils.text_types import Name


class UpdateCampaignInput(BaseModel):
    """A field that is not sent stays as it is. Variables and audience are replaced completely."""

    model_config = ConfigDict(extra="forbid")

    name: Name = ""
    template_id: UUID = UUID(int=0)
    variables: Variables = {}
    audience: Audience = Audience()

    @model_validator(mode="after")
    def must_change_something(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("Send at least one field.")
        return self
