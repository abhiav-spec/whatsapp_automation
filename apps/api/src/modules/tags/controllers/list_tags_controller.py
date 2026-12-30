"""GET /tags"""

from modules.tags.dto.tag_dto import TagDto
from modules.tags.services.list_tags_service import list_tags
from shared.database.session import Db
from shared.middleware.require_role import AnyUser


async def list_tags_controller(_user: AnyUser, db: Db) -> list[TagDto]:
    rows = await list_tags(db)
    return [
        TagDto(id=tag.id, name=tag.name, contact_count=count, created_at=tag.created_at)
        for tag, count in rows
    ]
