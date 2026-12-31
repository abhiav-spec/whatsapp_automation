"""Save new tags."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import Text, column, func, select, values
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.contact import Tag


async def add_tag(db: AsyncSession, tag: Tag) -> None:
    db.add(tag)
    await db.flush()


async def add_missing_tags(db: AsyncSession, names: Sequence[str], user_id: UUID) -> Sequence[UUID]:
    """Return the IDs of the new tags only."""
    if not names:
        return []
    rows = [{"name": name, "created_by": user_id} for name in names]
    return (await db.scalars(insert(Tag).values(rows).on_conflict_do_nothing().returning(Tag.id))).all()


async def find_tags_by_name(db: AsyncSession, names: Sequence[str]) -> dict[str, UUID]:
    if not names:
        return {}
    # PostgreSQL compares the names, so that its rule for capital letters is the only one.
    wanted = values(column("name", Text), name="wanted").data([(name,) for name in names])
    query = select(wanted.c.name, Tag.id).join(Tag, func.lower(Tag.name) == func.lower(wanted.c.name))
    return {name: tag_id for name, tag_id in await db.execute(query)}
