"""The WhatsApp connection as the admin sees it. Never add the token here."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

Connection = Literal["not_set_up", "not_checked", "working", "old", "failing"]


class AccountStatusDto(BaseModel):
    connection: Connection
    missing_settings: list[str] = []  # names only
    check_error: str | None = None
    checked_at: datetime | None = None  # last check that worked
    display_phone: str | None = None
    number_status: str | None = None
    quality_rating: str | None = None
    daily_limit: int | None = None  # customers in 24 hours, empty when unlimited or unknown
    is_unlimited: bool = False
    sending_paused: bool = False
    pause_reason: str | None = None
    paused_at: datetime | None = None
