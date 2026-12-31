"""Save thousands of customers with a few queries."""

from collections.abc import Collection, Sequence
from itertools import batched
from uuid import UUID

from sqlalchemy import bindparam, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.contact import Contact, ContactTag

BATCH = 10_000  # PostgreSQL takes at most 65,535 values in one query


async def add_new_contacts(db: AsyncSession, rows: Sequence[dict]) -> int:
    """Skip numbers that are already saved. Return how many were new."""
    if not rows:
        return 0
    query = insert(Contact).on_conflict_do_nothing(constraint="contacts_phone_unique").returning(Contact.id)
    return len((await db.scalars(query, rows)).all())


async def lock_contacts_by_phone(db: AsyncSession, phones: Collection[str]) -> dict[str, Contact]:
    found: dict[str, Contact] = {}
    for some in batched(phones, BATCH):
        query = select(Contact).where(Contact.phone.in_(some)).order_by(Contact.id).with_for_update()
        for contact in await db.scalars(query, execution_options={"populate_existing": True}):
            found[contact.phone] = contact
    return found


async def fill_names(db: AsyncSession, names: Sequence[dict]) -> None:
    """Each row has contact_id and new_name."""
    if names:
        table = Contact.__table__
        query = update(table).where(table.c.id == bindparam("contact_id"))
        await db.execute(query.values(name=bindparam("new_name")), names)


async def add_tag_links(db: AsyncSession, links: Collection[tuple[UUID, UUID]]) -> None:
    if links:
        rows = [{"contact_id": contact_id, "tag_id": tag_id} for contact_id, tag_id in links]
        await db.execute(insert(ContactTag).on_conflict_do_nothing(), rows)
