"""End this login. It also works when the access token has already ended."""

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.auth.repositories.logout_repository import end_session, find_session_id
from shared.config.settings import Settings
from shared.constants.roles import Role
from shared.utils.access_token_util import read_access_token
from shared.utils.token_util import hash_token


async def logout(
    db: AsyncSession,
    settings: Settings,
    portal: Role,
    access_token: str | None,
    refresh_token: str | None,
    ip_address: str | None,
) -> None:
    async with db.begin():
        session_id = await find_session_id(db, hash_token(refresh_token)) if refresh_token else None
        if session_id is None:
            token = read_access_token(access_token or "", portal, settings.jwt_secret.get_secret_value())
            session_id = token.session_id if token else None
        user_id = await end_session(db, session_id, portal, datetime.now(UTC)) if session_id else None
        if user_id is not None:
            write_audit_log(
                db,
                AuditAction.LOGOUT,
                user_id=user_id,
                record_type="session",
                record_id=session_id,
                ip_address=ip_address,
            )
