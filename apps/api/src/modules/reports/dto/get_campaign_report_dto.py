"""Results of one campaign."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from modules.reports.dto.totals_dto import TotalsDto
from shared.database.models.campaign import CampaignStatus


class FailureDto(BaseModel):
    error_code: int | None
    reason: str
    count: int


class CampaignReportDto(BaseModel):
    campaign_id: UUID
    name: str
    status: CampaignStatus
    created_by_name: str
    started_at: datetime | None
    completed_at: datetime | None
    totals: TotalsDto
    skipped_because: dict[str, int]
    failures: list[FailureDto]  # the most frequent first
    replied: int  # customers, within 7 days
    opted_out: int
    estimated_cost: Decimal | None  # rupees with GST, from before sending
    cost_of_delivered: Decimal  # the same for the messages that arrived, because Meta charges only for these
