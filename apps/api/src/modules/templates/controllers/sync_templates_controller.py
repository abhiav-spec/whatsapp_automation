"""POST /templates/sync"""

from fastapi import Request

from modules.templates.dto.sync_templates_dto import SyncTemplatesDto
from modules.templates.services.sync_templates_service import sync_for_admin
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AdminUser
from shared.whatsapp.client import WhatsApp


async def sync_templates_controller(
    request: Request, admin: AdminUser, db: Db, whatsapp: WhatsApp
) -> SyncTemplatesDto:
    return await sync_for_admin(db, admin, whatsapp, client_ip(request))
