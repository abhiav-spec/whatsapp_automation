"""Read the consent history, newest first."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import Row, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.consent import ConsentEvent
from shared.database.models.user import User


async def list_events(
    db: AsyncSession, contact_id: UUID, limit: int
) -> Sequence[Row[tuple[ConsentEvent, str | None]]]:
    query = (
        select(ConsentEvent, User.name)
        .outerjoin(User, User.id == ConsentEvent.user_id)
        .where(ConsentEvent.contact_id == contact_id)
        .order_by(ConsentEvent.id.desc())
        .limit(limit)
    )
    return (await db.execute(query)).all()
