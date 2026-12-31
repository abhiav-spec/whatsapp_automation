"""POST /settings/whatsapp/resume"""

from fastapi import Request

from modules.whatsapp_account.dto.get_account_status_dto import AccountStatusDto
from modules.whatsapp_account.services.resume_sending_service import resume_sending
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AdminUser
from shared.whatsapp.client import WhatsApp


async def resume_sending_controller(
    request: Request, admin: AdminUser, db: Db, whatsapp: WhatsApp
) -> AccountStatusDto:
    return await resume_sending(db, admin, whatsapp, client_ip(request))
