"""One page of accounts."""

from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from modules.users.repositories import list_users_repository
from modules.users.validations.list_users_validation import ListUsersInput
from shared.database.models.user import User


async def list_users(db: AsyncSession, filters: ListUsersInput) -> tuple[Sequence[User], int]:
    async with db.begin():
        return await list_users_repository.list_users(db, filters)
