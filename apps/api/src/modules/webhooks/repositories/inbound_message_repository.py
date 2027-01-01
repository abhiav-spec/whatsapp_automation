"""Save what a customer wrote."""

from datetime import datetime
from typing import Any

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.inbound_message import InboundMessage


async def add_inbound_message(db: AsyncSession, **values: Any) -> InboundMessage | None:
    """None if it is saved already."""
    row = insert(InboundMessage).values(**values).on_conflict_do_nothing(index_elements=["wamid"])
    return await db.scalar(row.returning(InboundMessage))


async def delete_messages_of_strangers(db: AsyncSession, before: datetime) -> None:
    """People who are not customers cannot be erased by an admin, so their messages do not stay."""
    await db.execute(
        delete(InboundMessage).where(InboundMessage.contact_id.is_(None), InboundMessage.created_at < before)
    )
