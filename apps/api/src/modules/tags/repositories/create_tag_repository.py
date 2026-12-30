"""Save a new tag."""

from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.contact import Tag


async def add_tag(db: AsyncSession, tag: Tag) -> None:
    db.add(tag)
    await db.flush()
