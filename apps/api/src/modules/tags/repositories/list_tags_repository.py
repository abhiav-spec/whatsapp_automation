"""Read tags."""

from collections.abc import Collection, Sequence
from uuid import UUID

from sqlalchemy import Row, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.contact import ContactTag, Tag


async def list_tags_with_counts(db: AsyncSession) -> Sequence[Row[tuple[Tag, int]]]:
    query = (
        select(Tag, func.count(ContactTag.contact_id))
        .outerjoin(ContactTag, ContactTag.tag_id == Tag.id)
        .group_by(Tag.id)
        .order_by(func.lower(Tag.name))
    )
    return (await db.execute(query)).all()


async def count_tags(db: AsyncSession, tag_ids: Collection[UUID]) -> int:
    return await db.scalar(select(func.count()).select_from(Tag).where(Tag.id.in_(tag_ids))) or 0
