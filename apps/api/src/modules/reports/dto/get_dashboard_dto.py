"""The first page of both portals."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from modules.reports.dto.totals_dto import TotalsDto
from shared.database.models.campaign import CampaignStatus


class CustomersDto(BaseModel):
    total: int
    with_consent: int
    opted_out: int


class RecentCampaignDto(BaseModel):
    id: UUID
    name: str
    status: CampaignStatus
    created_by_name: str
    created_at: datetime
    totals: TotalsDto


class DashboardDto(BaseModel):
    since: datetime
    messages: TotalsDto  # those we began to send since then
    campaigns: dict[CampaignStatus, int]
    recent_campaigns: list[RecentCampaignDto]
    customers: CustomersDto
    open_follow_ups: int
    sending_paused: bool
    open_alerts: int | None  # only for admins
