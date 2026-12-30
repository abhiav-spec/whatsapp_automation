"""Checks shared by every change to an existing account."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.users.repositories.find_user_repository import lock_users
from shared.constants.roles import Role
from shared.database.models.user import User
from shared.errors.app_errors import NotFound, NotLoggedIn, RuleBroken
from shared.middleware.authenticate import CurrentUser


async def lock_account(db: AsyncSession, admin: CurrentUser, user_id: UUID) -> User:
    """Lock the account and the admin who changes it.

    The admin is checked again under the lock. Without this, two admins who disable
    each other at the same moment would leave nobody who can log in.
    """
    users = await lock_users(db, admin.id, user_id)
    actor = users.get(admin.id)
    if actor is None or not actor.is_active or actor.role is not Role.ADMIN:
        raise NotLoggedIn
    if user_id not in users:
        raise NotFound("This account does not exist.")
    return users[user_id]


def refuse_own_account(admin: CurrentUser, user_id: UUID, message: str) -> None:
    if admin.id == user_id:
        raise RuleBroken(message, code="own_account")
