"""The result of one upload. Staff see only their own."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.imports.constants.import_constants import STOPPED_AFTER
from modules.imports.repositories.imports_repository import database_time, find_import, lock_running_import
from shared.constants.roles import Role
from shared.database.models.import_file import ImportFile, ImportStatus
from shared.errors.app_errors import NotFound
from shared.middleware.authenticate import CurrentUser

STOPPED = "The server stopped while reading this file. Nothing was saved. Please upload it again."


async def find_own_import(db: AsyncSession, user: CurrentUser, import_id: UUID) -> ImportFile:
    import_file = await find_import(db, import_id)
    if import_file is None or (user.role is not Role.ADMIN and import_file.user_id != user.id):
        raise NotFound("This upload does not exist.")
    return import_file


async def get_import(db: AsyncSession, user: CurrentUser, import_id: UUID) -> ImportFile:
    async with db.begin():
        import_file = await find_own_import(db, user, import_id)
        if import_file.status is ImportStatus.PROCESSING:
            now = await database_time(db)
            # A task that still works holds the lock. No lock after this time means the server stopped.
            if now - import_file.created_at > STOPPED_AFTER and await lock_running_import(db, import_id):
                import_file.status = ImportStatus.FAILED
                import_file.error = STOPPED
                import_file.completed_at = now
    return import_file
