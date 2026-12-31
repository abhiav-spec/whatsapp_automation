"""One campaign."""

from datetime import datetime
from decimal import Decimal
from typing import Self
from uuid import UUID

from pydantic import BaseModel

from modules.campaigns.validations.campaign_input import Audience, Variables
from shared.database.models.campaign import Campaign, CampaignStatus


class CampaignDto(BaseModel):
    id: UUID
    name: str
    status: CampaignStatus
    template_id: UUID
    variables: Variables
    audience: Audience
    requires_approval: bool
    scheduled_at: datetime | None
    estimated_cost: Decimal | None  # rupees, with GST
    pause_reason: str | None
    created_by: UUID
    created_at: datetime
    confirmed_at: datetime | None
    approved_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None

    @classmethod
    def of(cls, campaign: Campaign) -> Self:
        same = cls.model_fields.keys() - {"variables", "audience"}
        return cls(
            **{name: getattr(campaign, name) for name in same},
            variables=campaign.variable_map,
            audience=campaign.audience,
        )
