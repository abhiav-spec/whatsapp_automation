"""Accept a file. The rows are read later, in the background."""

import asyncio
import re

from sqlalchemy.ext.asyncio import AsyncSession

from modules.imports.repositories.imports_repository import add_import
from modules.imports.utils.file_reader_util import check_file
from shared.database.models.import_file import ImportFile
from shared.middleware.authenticate import CurrentUser


async def start_import(db: AsyncSession, user: CurrentUser, data: bytes, file_name: str) -> ImportFile:
    await asyncio.to_thread(check_file, data, file_name)
    shown_name = re.sub(r"[\x00-\x1f\x7f]", "", re.split(r"[/\\]", file_name)[-1])[-200:]
    import_file = ImportFile(user_id=user.id, file_name=shown_name)
    async with db.begin():
        await add_import(db, import_file)
    return import_file
