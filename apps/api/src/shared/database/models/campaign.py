"""campaigns."""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any
from uuid import UUID

from sqlalchemy import Enum, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from shared.database.models.base import Base, CreatedAt, UuidKey


class CampaignStatus(StrEnum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    SCHEDULED = "scheduled"
    SENDING = "sending"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


campaign_status_type = Enum(
    CampaignStatus, name="campaign_status", values_callable=lambda values: [v.value for v in values]
)


class Campaign(Base):
    __tablename__ = "campaigns"

    id: Mapped[UuidKey]
    name: Mapped[str]
    template_id: Mapped[UUID] = mapped_column(ForeignKey("templates.id"))
    body_snapshot: Mapped[str | None]  # message text as confirmed
    variable_map: Mapped[dict[str, Any]] = mapped_column(JSONB)
    audience: Mapped[dict[str, Any]] = mapped_column(JSONB)
    status: Mapped[CampaignStatus] = mapped_column(campaign_status_type, default=CampaignStatus.DRAFT)
    requires_approval: Mapped[bool] = mapped_column(default=False)
    scheduled_at: Mapped[datetime | None]
    estimated_cost: Mapped[Decimal | None]  # rupees, with GST
    pause_reason: Mapped[str | None]
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    confirmed_at: Mapped[datetime | None]
    approved_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    approved_at: Mapped[datetime | None]
    started_at: Mapped[datetime | None]
    completed_at: Mapped[datetime | None]
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[CreatedAt]
