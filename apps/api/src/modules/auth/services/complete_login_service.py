"""Start a session after every check has passed."""

from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.auth.constants.session_constants import ACCESS_TOKEN_LIFETIME, LOGIN_TIMES
from modules.auth.repositories.login_repository import add_session
from shared.config.settings import Settings
from shared.constants.roles import Role
from shared.database.models.user import RefreshToken, User, UserSession
from shared.middleware.authenticate import CurrentUser
from shared.utils.access_token_util import create_access_token
from shared.utils.token_util import hash_token, new_token


@dataclass(frozen=True)
class Client:
    """Where a request came from."""

    ip_address: str | None
    user_agent: str | None


@dataclass(frozen=True)
class IssuedLogin:
    user: CurrentUser
    access_token: str
    refresh_token: str
    refresh_expires_at: datetime


def issue(user: User, session: UserSession, refresh: str, refresh_expires_at: datetime, settings: Settings):
    secret = settings.jwt_secret.get_secret_value()
    return IssuedLogin(
        user=CurrentUser(user.id, session.id, user.name, user.email, user.role, user.must_change_password),
        access_token=create_access_token(user.id, session.id, session.portal, secret, ACCESS_TOKEN_LIFETIME),
        refresh_token=refresh,
        refresh_expires_at=refresh_expires_at,
    )


async def complete_login(
    db: AsyncSession, settings: Settings, user: User, portal: Role, client: Client, now: datetime
) -> IssuedLogin:
    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = now
    times = LOGIN_TIMES[portal]
    session = UserSession(
        id=uuid4(),
        user_id=user.id,
        portal=portal,
        ip_address=client.ip_address,
        user_agent=(client.user_agent or "")[:300] or None,
        expires_at=now + times.longest,
    )
    refresh = new_token()
    token = RefreshToken(session_id=session.id, token_hash=hash_token(refresh), expires_at=now + times.idle)
    await add_session(db, session, token)
    write_audit_log(
        db,
        AuditAction.LOGIN,
        user_id=user.id,
        record_type="session",
        record_id=session.id,
        ip_address=client.ip_address,
    )
    return issue(user, session, refresh, token.expires_at, settings)
