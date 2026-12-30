"""GET /health"""

from fastapi import Request, Response

from modules.health.dto.check_health_dto import HealthDto
from modules.health.services.check_health_service import check_health


async def check_health_controller(request: Request, response: Response) -> HealthDto:
    health = await check_health(request.app.state.engine)
    if health.status != "ok":
        response.status_code = 503
    return health
