"""Addresses of this module. Every controller asks for AdminUser, so only admins get in."""

from fastapi import APIRouter, Depends

from modules.whatsapp_account.controllers.get_account_status_controller import get_account_status_controller
from modules.whatsapp_account.controllers.resume_sending_controller import resume_sending_controller
from shared.middleware.rate_limit import limit_by_address

router = APIRouter(prefix="/settings/whatsapp", tags=["whatsapp account"])

resume_limit = Depends(limit_by_address("resume-sending", limit=10, seconds=60))  # each try asks Meta

router.get("")(get_account_status_controller)
router.post("/resume", dependencies=[resume_limit])(resume_sending_controller)
