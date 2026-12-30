"""POST /users/{id}/reset-otp"""

from uuid import UUID

from fastapi import Request

from modules.users.services.reset_otp_service import reset_otp
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AdminUser


async def reset_otp_controller(user_id: UUID, request: Request, admin: AdminUser, db: Db) -> None:
    await reset_otp(db, admin, user_id, client_ip(request))
