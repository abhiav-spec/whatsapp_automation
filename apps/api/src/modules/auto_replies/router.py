"""Addresses of this module."""

from fastapi import APIRouter

from modules.auto_replies.controllers.create_rule_controller import create_rule_controller
from modules.auto_replies.controllers.list_rules_controller import list_rules_controller
from modules.auto_replies.controllers.update_rule_controller import update_rule_controller

router = APIRouter(prefix="/auto-replies", tags=["auto-replies"])

router.get("")(list_rules_controller)
router.post("", status_code=201)(create_rule_controller)
router.patch("/{rule_id}")(update_rule_controller)
