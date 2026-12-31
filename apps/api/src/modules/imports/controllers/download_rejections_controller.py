"""GET /imports/{id}/rejections"""

from uuid import UUID

from fastapi import Response

from modules.imports.services.download_rejections_service import download_rejections
from shared.database.session import Db
from shared.middleware.require_role import AnyUser


async def download_rejections_controller(import_id: UUID, user: AnyUser, db: Db) -> Response:
    file = await download_rejections(db, user, import_id)
    headers = {"Content-Disposition": 'attachment; filename="rejected-rows.csv"'}
    return Response(file, media_type="text/csv", headers=headers)
