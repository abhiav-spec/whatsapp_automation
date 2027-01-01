"""Addresses of this module."""

from fastapi import APIRouter

from modules.follow_ups.controllers.close_follow_up_controller import close_follow_up_controller
from modules.follow_ups.controllers.list_follow_ups_controller import list_follow_ups_controller

router = APIRouter(prefix="/follow-ups", tags=["follow-ups"])

router.get("")(list_follow_ups_controller)
router.post("/{follow_up_id}/close", status_code=204)(close_follow_up_controller)
