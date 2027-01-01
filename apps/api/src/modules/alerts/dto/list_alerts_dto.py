"""One problem."""

from datetime import datetime
from typing import Any, Self
from uuid import UUID

from pydantic import BaseModel

from shared.database.models.alert import Alert


class AlertDto(BaseModel):
    id: UUID
    key: str  # token_expired, campaign:<id>...
    message: str
    details: dict[str, Any]
    created_at: datetime
    resolved_at: datetime | None
    resolved_by_name: str | None

    @classmethod
    def of(cls, alert: Alert, resolved_by_name: str | None) -> Self:
        return cls(
            id=alert.id,
            key=alert.alert_key,
            message=alert.message,
            details=alert.details,
            created_at=alert.created_at,
            resolved_at=alert.resolved_at,
            resolved_by_name=resolved_by_name,
        )
