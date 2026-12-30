"""POST /tags"""

from fastapi import Request

from modules.tags.dto.tag_dto import TagDto
from modules.tags.services.create_tag_service import create_tag
from modules.tags.validations.create_tag_validation import CreateTagInput
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AnyUser


async def create_tag_controller(body: CreateTagInput, request: Request, user: AnyUser, db: Db) -> TagDto:
    tag = await create_tag(db, user, body.name, client_ip(request))
    return TagDto(id=tag.id, name=tag.name, contact_count=0, created_at=tag.created_at)
