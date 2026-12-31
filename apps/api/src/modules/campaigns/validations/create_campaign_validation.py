"""A new draft. Variables and audience can be added later."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict

from modules.campaigns.validations.campaign_input import Audience, Variables
from shared.utils.text_types import Name


class CreateCampaignInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    template_id: UUID
    variables: Variables = {}
    audience: Audience = Audience()
