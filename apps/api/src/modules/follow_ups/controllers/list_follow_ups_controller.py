"""GET /follow-ups"""

from typing import Annotated

from fastapi import Query

from modules.follow_ups.dto.list_follow_ups_dto import FollowUpDto
from modules.follow_ups.services.list_follow_ups_service import list_follow_ups
from modules.follow_ups.validations.list_follow_ups_validation import ListFollowUpsInput
from shared.database.session import Db
from shared.dto.page_dto import PageDto
from shared.middleware.require_role import AnyUser


async def list_follow_ups_controller(
    filters: Annotated[ListFollowUpsInput, Query()], user: AnyUser, db: Db
) -> PageDto[FollowUpDto]:
    items, total = await list_follow_ups(db, user, filters)
    return PageDto(items=items, total=total, page=filters.page, page_size=filters.page_size)
