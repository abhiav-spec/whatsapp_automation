"""Add to the consent history. The database then changes the customer's status itself."""

from collections.abc import Sequence

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.consent import ConsentEvent
from shared.database.models.contact import Contact


async def add_event(db: AsyncSession, contact: Contact, event: ConsentEvent) -> None:
    db.add(event)
    await db.flush()
    await db.refresh(contact)  # read the new status back


async def add_events(db: AsyncSession, rows: Sequence[dict]) -> None:
    if rows:
        await db.execute(insert(ConsentEvent), rows)
