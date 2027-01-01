"""Customers who need a person. Staff see only their own."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.follow_ups.constants.follow_up_constants import MESSAGES_SHOWN
from modules.follow_ups.dto.list_follow_ups_dto import FollowUpDto
from modules.follow_ups.repositories import list_follow_ups_repository
from modules.follow_ups.validations.list_follow_ups_validation import ListFollowUpsInput
from shared.constants.roles import Role
from shared.middleware.authenticate import CurrentUser


async def list_follow_ups(
    db: AsyncSession, user: CurrentUser, filters: ListFollowUpsInput
) -> tuple[list[FollowUpDto], int]:
    only_of = None if user.role is Role.ADMIN else user.id
    async with db.begin():
        rows, total = await list_follow_ups_repository.list_follow_ups(db, filters, only_of)
        ids = [follow_up.id for follow_up, _, _ in rows]
        messages = await list_follow_ups_repository.newest_messages(db, ids, MESSAGES_SHOWN)
    items = [
        FollowUpDto.of(follow_up, contact, staff_name, messages.get(follow_up.id, []))
        for follow_up, contact, staff_name in rows
    ]
    return items, total


async def count_open_follow_ups(db: AsyncSession, only_of: UUID | None) -> int:
    """For the dashboard. The caller opens the transaction."""
    return await list_follow_ups_repository.count_open(db, only_of)
