"""Which portal sent the request, and was it really our page?"""

from typing import Annotated

from fastapi import Depends, Header, Request

from shared.config.settings import Settings
from shared.constants.roles import Role
from shared.errors.app_errors import NotAllowed

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def _allowed_origins(request: Request, portal: Role, settings: Settings) -> set[str]:
    allowed = {settings.admin_portal_origin if portal is Role.ADMIN else settings.staff_portal_origin}
    if not settings.is_production:
        allowed.add(str(request.base_url).rstrip("/"))  # lets the /docs page work on your computer
    return allowed


def get_portal(
    request: Request,
    x_portal: Annotated[Role, Header(description="admin or staff")],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> Role:
    """The header only chooses which cookies are read. The session must still belong to that portal."""
    origin = request.headers.get("origin")
    if (
        request.method not in SAFE_METHODS
        and origin
        and origin not in _allowed_origins(request, x_portal, settings)
    ):
        raise NotAllowed(code="wrong_origin")
    return x_portal


AppSettings = Annotated[Settings, Depends(get_app_settings)]
Portal = Annotated[Role, Depends(get_portal)]
