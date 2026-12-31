"""Meta's 24-hour limit. It counts customers, not messages."""

from collections.abc import Sequence
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from modules.messages.constants.message_constants import PUBLISH_AGAIN_AFTER
from modules.messages.repositories.message_repository import recent_contacts
from shared.database.models.message import Message

DAY = timedelta(hours=24)


async def within_daily_limit(
    db: AsyncSession, messages: Sequence[Message], limit: int | None, moment: datetime
) -> list[Message]:
    """Those that may go out now. A customer who already got one today does not count again."""
    if limit is None:
        return list(messages)
    ids = {message.contact_id for message in messages}
    used, known = await recent_contacts(db, moment - DAY, moment - PUBLISH_AGAIN_AFTER, ids)
    allowed = []
    for message in messages:
        if message.contact_id not in known:
            if used >= limit:
                continue
            used += 1
            known.add(message.contact_id)
        allowed.append(message)
    return allowed
