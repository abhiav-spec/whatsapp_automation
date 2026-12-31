"""whatsapp_account."""

from datetime import datetime

from sqlalchemy import FetchedValue
from sqlalchemy.orm import Mapped, mapped_column

from shared.database.models.base import Base


class WhatsAppAccount(Base):
    __tablename__ = "whatsapp_account"

    phone_number_id: Mapped[str] = mapped_column(primary_key=True)
    display_phone: Mapped[str | None]
    daily_limit: Mapped[int] = mapped_column(server_default=FetchedValue())
    is_unlimited: Mapped[bool] = mapped_column(server_default=FetchedValue())
    quality_rating: Mapped[str | None]
    number_status: Mapped[str | None]
    sending_paused: Mapped[bool] = mapped_column(server_default=FetchedValue())
    pause_reason: Mapped[str | None]
    paused_at: Mapped[datetime | None]
    checked_at: Mapped[datetime | None]
    check_error: Mapped[str | None]
    updated_at: Mapped[datetime] = mapped_column(server_default=FetchedValue())
