"""Addresses of this module."""

from fastapi import APIRouter, Response

from modules.reports.controllers.export_campaign_report_controller import export_campaign_report_controller
from modules.reports.controllers.get_campaign_report_controller import get_campaign_report_controller
from modules.reports.controllers.get_dashboard_controller import get_dashboard_controller

router = APIRouter(tags=["reports"])

router.get("/dashboard")(get_dashboard_controller)
router.get("/campaigns/{campaign_id}/report")(get_campaign_report_controller)
router.get(
    "/campaigns/{campaign_id}/report/export",
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}}},
)(export_campaign_report_controller)
