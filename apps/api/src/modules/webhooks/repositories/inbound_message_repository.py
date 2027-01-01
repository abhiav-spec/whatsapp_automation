"""Save what a customer wrote."""

from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.inbound_message import InboundMessage


async def add_inbound_message(db: AsyncSession, **values: Any) -> None:
    await db.execute(insert(InboundMessage).values(**values).on_conflict_do_nothing(index_elements=["wamid"]))
