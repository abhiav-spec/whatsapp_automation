"""Joins every module's router."""

from fastapi import FastAPI

from modules.auth.router import router as auth_router
from modules.health.router import router as health_router
from shared.constants.cookies import API_PATH


def add_routers(app: FastAPI) -> None:
    app.include_router(health_router)
    app.include_router(auth_router, prefix=API_PATH)
