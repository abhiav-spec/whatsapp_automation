"""GET /contacts/export"""

from datetime import datetime
from typing import Annotated

from fastapi import Query, Request, Response

from modules.contacts.services.export_contacts_service import export_contacts
from modules.contacts.validations.contact_filters import ContactFilters
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AdminUser
from shared.utils.time_util import INDIA


async def export_contacts_controller(
    filters: Annotated[ContactFilters, Query()], request: Request, admin: AdminUser, db: Db
) -> Response:
    file = await export_contacts(db, admin, filters, client_ip(request))
    name = f"contacts-{datetime.now(INDIA):%Y-%m-%d}.csv"
    headers = {"Content-Disposition": f'attachment; filename="{name}"'}
    return Response(file, media_type="text/csv", headers=headers)
