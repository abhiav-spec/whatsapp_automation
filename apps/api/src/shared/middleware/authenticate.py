"""Is the user logged in? Checked against the database on every request."""

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.constants.cookies import access_cookie
from shared.constants.roles import Role
from shared.database.models.user import User, UserSession
from shared.database.session import get_session
from shared.errors.app_errors import NotLoggedIn
from shared.middleware.portal import AppSettings, Portal
from shared.utils.access_token_util import read_access_token


@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    session_id: UUID
    name: str
    email: str
    role: Role
    must_change_password: bool


async def authenticate(
    request: Request, portal: Portal, settings: AppSettings, db: Annotated[AsyncSession, Depends(get_session)]
) -> CurrentUser:
    cookie = request.cookies.get(access_cookie(portal), "")
    token = read_access_token(cookie, portal, settings.jwt_secret.get_secret_value())
    if token is None:
        raise NotLoggedIn
    query = (
        select(User)
        .join(UserSession, UserSession.user_id == User.id)
        .where(
            UserSession.id == token.session_id,
            UserSession.user_id == token.user_id,
            UserSession.portal == portal,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > func.now(),
            User.is_active,
            User.role == portal,
        )
    )
    async with db.begin():
        user = await db.scalar(query)
    if user is None:
        raise NotLoggedIn
    return CurrentUser(user.id, token.session_id, user.name, user.email, user.role, user.must_change_password)
