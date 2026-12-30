"""Swap a refresh token for new tokens. Each one works once."""

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from modules.alerts.services.raise_alert_service import raise_alert
from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.auth.constants.session_constants import LOGIN_TIMES, REUSE_ALLOWANCE
from modules.auth.repositories.refresh_token_repository import add_refresh_token, lock_session_by_token
from modules.auth.services.complete_login_service import Client, IssuedLogin, issue
from shared.config.settings import Settings
from shared.constants.roles import Role
from shared.database.models.user import RefreshToken
from shared.errors.app_errors import NotLoggedIn
from shared.utils.token_util import hash_token, new_token


async def refresh_token(
    db: AsyncSession, settings: Settings, portal: Role, token_text: str | None, client: Client
) -> IssuedLogin:
    if not token_text:
        raise NotLoggedIn
    result = None
    async with db.begin():
        found = await lock_session_by_token(db, hash_token(token_text))
        now = datetime.now(UTC)
        if found is None:
            raise NotLoggedIn
        token, session, user = found
        if (
            session.portal != portal
            or session.revoked_at is not None
            or session.expires_at <= now
            or not user.is_active
            or user.role != portal
        ):
            raise NotLoggedIn
        if token.used_at is not None and now - token.used_at > REUSE_ALLOWANCE:
            # Two people have this token. Nobody can tell who is real, so the login ends.
            session.revoked_at = now
            details = {"user_id": str(user.id), "session_id": str(session.id)}
            write_audit_log(
                db,
                AuditAction.REFRESH_REUSED,
                user_id=None,
                record_type="session",
                record_id=session.id,
                ip_address=client.ip_address,
                details=details,
            )
            await raise_alert(
                db,
                f"refresh_reused:{session.id}",
                "A login was ended because its token was used twice. It may have been copied.",
                details,
            )
        elif token.expires_at > now:
            token.used_at = token.used_at or now
            text = new_token()
            expires_at = min(now + LOGIN_TIMES[portal].idle, session.expires_at)
            add_refresh_token(
                db, RefreshToken(session_id=session.id, token_hash=hash_token(text), expires_at=expires_at)
            )
            result = issue(user, session, text, expires_at, settings)
    if result is None:  # raised after an ended login is saved
        raise NotLoggedIn
    return result
