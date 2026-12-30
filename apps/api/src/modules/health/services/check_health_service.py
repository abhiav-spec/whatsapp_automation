"""Check what the API depends on."""

import asyncio
import logging

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from modules.health.dto.check_health_dto import HealthDto
from shared.database.health import check_database

log = logging.getLogger("health")


async def check_health(engine: AsyncEngine) -> HealthDto:
    try:
        await asyncio.wait_for(check_database(engine), timeout=35)
    except (SQLAlchemyError, TimeoutError, OSError) as error:
        log.error("Database check failed: %s", type(error).__name__)
        return HealthDto(status="problem", database="problem")
    return HealthDto(status="ok", database="ok")
