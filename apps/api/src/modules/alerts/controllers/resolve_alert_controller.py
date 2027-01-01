"""POST /alerts/{id}/resolve"""

from uuid import UUID

from fastapi import Request

from modules.alerts.dto.list_alerts_dto import AlertDto
from modules.alerts.services.resolve_alert_service import resolve_alert
from shared.database.session import Db
from shared.middleware.portal import AppSettings
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AdminUser


async def resolve_alert_controller(
    alert_id: UUID, request: Request, admin: AdminUser, db: Db, settings: AppSettings
) -> AlertDto:
    return AlertDto.of(await resolve_alert(db, settings, admin, alert_id, client_ip(request)), admin.name)
