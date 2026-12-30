"""Search accounts."""

from collections.abc import Sequence

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from modules.users.validations.list_users_validation import ListUsersInput
from shared.database.models.user import User


async def list_users(db: AsyncSession, filters: ListUsersInput) -> tuple[Sequence[User], int]:
    rules = []
    if filters.search:
        # autoescape: % and _ are searched as plain characters
        rules.append(
            or_(
                User.name.icontains(filters.search, autoescape=True),
                User.email.icontains(filters.search, autoescape=True),
            )
        )
    if filters.role is not None:
        rules.append(User.role == filters.role)
    if filters.is_active is not None:
        rules.append(User.is_active.is_(filters.is_active))
    total = await db.scalar(select(func.count()).select_from(User).where(*rules)) or 0
    query = select(User).where(*rules).order_by(func.lower(User.name), User.id)
    users = await db.scalars(query.offset(filters.offset).limit(filters.page_size))
    return users.all(), total
