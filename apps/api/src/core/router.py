"""Joins every module's router."""

from fastapi import FastAPI

from modules.alerts.router import router as alerts_router
from modules.auth.router import router as auth_router
from modules.auto_replies.router import router as auto_replies_router
from modules.campaigns.router import router as campaigns_router
from modules.consent.router import router as consent_router
from modules.contacts.router import router as contacts_router
from modules.follow_ups.router import router as follow_ups_router
from modules.health.router import router as health_router
from modules.imports.router import router as imports_router
from modules.reports.router import router as reports_router
from modules.tags.router import router as tags_router
from modules.templates.router import router as templates_router
from modules.users.router import router as users_router
from modules.webhooks.router import router as webhooks_router
from modules.whatsapp_account.router import router as whatsapp_account_router
from shared.constants.cookies import API_PATH


def add_routers(app: FastAPI) -> None:
    app.include_router(health_router)
    app.include_router(webhooks_router)
    app.include_router(auth_router, prefix=API_PATH)
    app.include_router(users_router, prefix=API_PATH)
    app.include_router(contacts_router, prefix=API_PATH)
    app.include_router(imports_router, prefix=API_PATH)
    app.include_router(tags_router, prefix=API_PATH)
    app.include_router(consent_router, prefix=API_PATH)
    app.include_router(whatsapp_account_router, prefix=API_PATH)
    app.include_router(templates_router, prefix=API_PATH)
    app.include_router(campaigns_router, prefix=API_PATH)
    app.include_router(auto_replies_router, prefix=API_PATH)
    app.include_router(follow_ups_router, prefix=API_PATH)
    app.include_router(reports_router, prefix=API_PATH)
    app.include_router(alerts_router, prefix=API_PATH)
