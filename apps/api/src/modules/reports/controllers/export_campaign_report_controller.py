"""GET /campaigns/{id}/report/export"""

from datetime import datetime
from uuid import UUID

from fastapi import Request, Response

from modules.reports.services.export_campaign_report_service import export_campaign_report
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AnyUser
from shared.utils.time_util import INDIA


async def export_campaign_report_controller(
    campaign_id: UUID, request: Request, user: AnyUser, db: Db
) -> Response:
    file = await export_campaign_report(db, user, campaign_id, client_ip(request))
    # Not the name of the campaign, because that can hold any character.
    name = f"campaign-report-{datetime.now(INDIA):%Y-%m-%d}.csv"
    headers = {"Content-Disposition": f'attachment; filename="{name}"'}
    return Response(file, media_type="text/csv", headers=headers)
