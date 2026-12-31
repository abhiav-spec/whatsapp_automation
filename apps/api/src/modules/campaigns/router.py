"""Addresses of this module."""

from fastapi import APIRouter

from modules.campaigns.controllers.approve_campaign_controller import approve_campaign_controller
from modules.campaigns.controllers.cancel_campaign_controller import cancel_campaign_controller
from modules.campaigns.controllers.confirm_campaign_controller import confirm_campaign_controller
from modules.campaigns.controllers.create_campaign_controller import create_campaign_controller
from modules.campaigns.controllers.get_campaign_controller import get_campaign_controller
from modules.campaigns.controllers.list_campaigns_controller import list_campaigns_controller
from modules.campaigns.controllers.pause_campaign_controller import pause_campaign_controller
from modules.campaigns.controllers.preview_campaign_controller import preview_campaign_controller
from modules.campaigns.controllers.resume_campaign_controller import resume_campaign_controller
from modules.campaigns.controllers.test_campaign_controller import test_campaign_controller
from modules.campaigns.controllers.update_campaign_controller import update_campaign_controller

router = APIRouter(prefix="/campaigns", tags=["campaigns"])

router.post("", status_code=201)(create_campaign_controller)
router.get("")(list_campaigns_controller)
router.get("/{campaign_id}")(get_campaign_controller)
router.patch("/{campaign_id}")(update_campaign_controller)
router.get("/{campaign_id}/preview")(preview_campaign_controller)
router.post("/{campaign_id}/test", status_code=202)(test_campaign_controller)
router.post("/{campaign_id}/confirm")(confirm_campaign_controller)
router.post("/{campaign_id}/approve")(approve_campaign_controller)
router.post("/{campaign_id}/pause")(pause_campaign_controller)
router.post("/{campaign_id}/resume")(resume_campaign_controller)
router.post("/{campaign_id}/cancel")(cancel_campaign_controller)
