"""For other modules: do these tags exist? The caller opens the transaction."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.tags.repositories.list_tags_repository import count_tags
from shared.errors.app_errors import RuleBroken


async def check_tags_exist(db: AsyncSession, tag_ids: set[UUID]) -> None:
    if tag_ids and await count_tags(db, tag_ids) != len(tag_ids):
        raise RuleBroken("One of the tags does not exist.", code="unknown_tag")
