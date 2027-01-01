"""GET /dashboard"""

from typing import Annotated

from fastapi import Query

from modules.reports.dto.get_dashboard_dto import DashboardDto
from modules.reports.services.get_dashboard_service import get_dashboard
from modules.reports.validations.get_dashboard_validation import DashboardInput
from shared.database.session import Db
from shared.middleware.portal import AppSettings
from shared.middleware.require_role import AnyUser


async def get_dashboard_controller(
    period: Annotated[DashboardInput, Query()], user: AnyUser, db: Db, settings: AppSettings
) -> DashboardDto:
    return await get_dashboard(db, settings, user, period.days)
