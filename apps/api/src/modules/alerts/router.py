"""Addresses of this module."""

from fastapi import APIRouter

from modules.alerts.controllers.list_alerts_controller import list_alerts_controller
from modules.alerts.controllers.resolve_alert_controller import resolve_alert_controller

router = APIRouter(prefix="/alerts", tags=["alerts"])

router.get("")(list_alerts_controller)
router.post("/{alert_id}/resolve")(resolve_alert_controller)
