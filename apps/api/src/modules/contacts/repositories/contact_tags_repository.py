"""The tags of customers."""

from collections import defaultdict
from collections.abc import Collection
from itertools import batched
from uuid import UUID

from sqlalchemy import delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.contact import ContactTag, Tag

BATCH = 10_000  # PostgreSQL takes at most 65,535 values in one query


async def tags_of(db: AsyncSession, contact_ids: Collection[UUID]) -> dict[UUID, list[Tag]]:
    """A few queries for all customers together. Customers without tags get an empty list."""
    tags: dict[UUID, list[Tag]] = defaultdict(list)
    for some_ids in batched(contact_ids, BATCH):
        query = (
            select(ContactTag.contact_id, Tag)
            .join(Tag, Tag.id == ContactTag.tag_id)
            .where(ContactTag.contact_id.in_(some_ids))
            .order_by(func.lower(Tag.name))
        )
        for contact_id, tag in await db.execute(query):
            tags[contact_id].append(tag)
    return tags


async def add_tags(db: AsyncSession, contact_id: UUID, tag_ids: Collection[UUID]) -> None:
    if tag_ids:
        await db.execute(insert(ContactTag), [{"contact_id": contact_id, "tag_id": t} for t in tag_ids])


async def remove_tags(db: AsyncSession, contact_id: UUID, tag_ids: Collection[UUID]) -> None:
    if tag_ids:
        await db.execute(
            delete(ContactTag).where(ContactTag.contact_id == contact_id, ContactTag.tag_id.in_(tag_ids))
        )
