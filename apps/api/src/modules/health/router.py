"""Addresses of this module."""

from fastapi import APIRouter, Depends

from modules.health.controllers.check_health_controller import check_health_controller
from modules.health.dto.check_health_dto import HealthDto
from shared.middleware.rate_limit import limit_by_address
from shared.middleware.require_role import public

router = APIRouter(tags=["health"])
rules = [Depends(public), Depends(limit_by_address("health", limit=60, seconds=60))]
router.add_api_route("/health", check_health_controller, response_model=HealthDto, dependencies=rules)
