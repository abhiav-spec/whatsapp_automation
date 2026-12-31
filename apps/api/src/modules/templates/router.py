"""Addresses of this module."""

from fastapi import APIRouter, Depends

from modules.templates.controllers.list_templates_controller import list_templates_controller
from modules.templates.controllers.sync_templates_controller import sync_templates_controller
from shared.middleware.rate_limit import limit_by_address

router = APIRouter(prefix="/templates", tags=["templates"])

sync_limit = Depends(limit_by_address("sync-templates", limit=10, seconds=60))  # each try asks Meta

router.get("")(list_templates_controller)
router.post("/sync", dependencies=[sync_limit])(sync_templates_controller)
