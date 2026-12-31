"""GET /settings/whatsapp"""

from modules.whatsapp_account.dto.get_account_status_dto import AccountStatusDto
from modules.whatsapp_account.services.get_account_status_service import get_account_status
from shared.database.session import Db
from shared.middleware.portal import AppSettings
from shared.middleware.require_role import AdminUser


async def get_account_status_controller(_: AdminUser, db: Db, settings: AppSettings) -> AccountStatusDto:
    return await get_account_status(db, settings)
