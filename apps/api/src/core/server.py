"""Middleware, routes and error handling.

Start it from apps/api:  python -m uvicorn core.server:create_app --factory --reload
"""

from fastapi import FastAPI

from core.bootstrap import lifespan
from core.router import add_routers
from shared.config.settings import Settings, get_settings
from shared.logger.logger import set_up_logging
from shared.middleware.error_handler import add_error_handlers
from shared.middleware.rate_limit import RateLimiter
from shared.middleware.request_id import RequestIdMiddleware
from shared.middleware.require_role import check_every_api_has_a_rule


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    set_up_logging()
    show_docs = not settings.is_production
    app = FastAPI(
        title="WhatsApp marketing automation API",
        lifespan=lifespan,
        docs_url="/docs" if show_docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if show_docs else None,
    )
    app.state.settings = settings
    app.state.rate_limiter = RateLimiter()
    app.add_middleware(RequestIdMiddleware)
    add_error_handlers(app)
    add_routers(app)
    check_every_api_has_a_rule(app)
    return app
