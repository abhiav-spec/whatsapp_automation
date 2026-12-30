"""DELETE /contacts/{id}"""

from uuid import UUID

from modules.contacts.services.erase_contact_service import erase_contact
from shared.database.session import Db
from shared.middleware.require_role import AdminUser


async def erase_contact_controller(contact_id: UUID, admin: AdminUser, db: Db) -> None:
    await erase_contact(db, admin, contact_id)
