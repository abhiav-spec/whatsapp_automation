"""Joins every module's router."""

from fastapi import FastAPI

from modules.auth.router import router as auth_router
from modules.health.router import router as health_router
from modules.users.router import router as users_router
from shared.constants.cookies import API_PATH


def add_routers(app: FastAPI) -> None:
    app.include_router(health_router)
    app.include_router(auth_router, prefix=API_PATH)
    app.include_router(users_router, prefix=API_PATH)
