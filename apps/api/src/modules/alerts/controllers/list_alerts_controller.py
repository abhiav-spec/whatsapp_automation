"""GET /alerts"""

from typing import Annotated

from fastapi import Query

from modules.alerts.dto.list_alerts_dto import AlertDto
from modules.alerts.services.list_alerts_service import list_alerts
from modules.alerts.validations.list_alerts_validation import ListAlertsInput
from shared.database.session import Db
from shared.dto.page_dto import PageDto
from shared.middleware.require_role import AdminUser


async def list_alerts_controller(
    filters: Annotated[ListAlertsInput, Query()], _admin: AdminUser, db: Db
) -> PageDto[AlertDto]:
    rows, total = await list_alerts(db, filters)
    items = [AlertDto.of(alert, name) for alert, name in rows]
    return PageDto(items=items, total=total, page=filters.page, page_size=filters.page_size)
