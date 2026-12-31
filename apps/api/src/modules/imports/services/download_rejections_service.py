"""The rejected rows as a CSV file."""

import asyncio
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.imports.repositories.rejections_repository import list_rejections
from modules.imports.services.get_import_service import find_own_import
from shared.middleware.authenticate import CurrentUser
from shared.utils.csv_util import make_csv

HEADER = ("row in your file", "name", "phone", "reason")


async def download_rejections(db: AsyncSession, user: CurrentUser, import_id: UUID) -> bytes:
    async with db.begin():
        await find_own_import(db, user, import_id)
        rejections = await list_rejections(db, import_id)
    rows = [(str(r.row_number), r.raw_name, r.raw_phone, r.reason) for r in rejections]
    return await asyncio.to_thread(make_csv, HEADER, rows)
