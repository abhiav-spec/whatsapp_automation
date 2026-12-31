"""GET /imports/{id}"""

from uuid import UUID

from modules.imports.dto.import_dto import ImportDto
from modules.imports.services.get_import_service import get_import
from shared.database.session import Db
from shared.middleware.require_role import AnyUser


async def get_import_controller(import_id: UUID, user: AnyUser, db: Db) -> ImportDto:
    return ImportDto.model_validate(await get_import(db, user, import_id))
