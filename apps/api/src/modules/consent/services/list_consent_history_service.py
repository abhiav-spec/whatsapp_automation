"""When and how a customer agreed or stopped. The caller opens the transaction."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import Row
from sqlalchemy.ext.asyncio import AsyncSession

from modules.consent.repositories.list_consent_events_repository import list_events
from shared.database.models.consent import ConsentEvent

LATEST = 50


async def list_consent_history(
    db: AsyncSession, contact_id: UUID
) -> Sequence[Row[tuple[ConsentEvent, str | None]]]:
    """Each row is the event and the name of the user who recorded it."""
    return await list_events(db, contact_id, LATEST)
