"""All tags with their number of customers."""

from collections.abc import Sequence

from sqlalchemy import Row
from sqlalchemy.ext.asyncio import AsyncSession

from modules.tags.repositories.list_tags_repository import list_tags_with_counts
from shared.database.models.contact import Tag


async def list_tags(db: AsyncSession) -> Sequence[Row[tuple[Tag, int]]]:
    async with db.begin():
        return await list_tags_with_counts(db)
