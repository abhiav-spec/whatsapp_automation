"""Who may use an API. Every API must say so, or the application does not start."""

from collections.abc import Callable
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Header, Request
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute

from shared.constants.roles import Role
from shared.errors.app_errors import NotAllowed
from shared.middleware.authenticate import CurrentUser, authenticate
from shared.middleware.csrf import check_csrf
from shared.middleware.portal import AppSettings


def access_rule(check: Callable[..., Any]) -> Callable[..., Any]:
    """Marks a dependency as one that decides who may use an API."""
    check.is_access_rule = True
    return check


def require_role(*roles: Role, allow_temporary_password: bool = False) -> Callable[..., Any]:
    if not roles:
        raise ValueError("Name at least one role")

    @access_rule
    def check(
        request: Request,
        user: Annotated[CurrentUser, Depends(authenticate)],
        settings: AppSettings,
        x_csrf_token: Annotated[str | None, Header()] = None,
    ) -> CurrentUser:
        check_csrf(request, x_csrf_token, user, settings)
        if user.role not in roles:
            raise NotAllowed
        if user.must_change_password and not allow_temporary_password:
            raise NotAllowed("Please set a new password first.", code="password_change_required")
        return user

    return check


AdminUser = Annotated[CurrentUser, Depends(require_role(Role.ADMIN))]
AnyUser = Annotated[CurrentUser, Depends(require_role(Role.ADMIN, Role.STAFF))]


@access_rule
def public() -> None:
    """For the few APIs that work without a login. The API makes its own checks."""


def _has_access_rule(dependant: Dependant) -> bool:
    return getattr(dependant.call, "is_access_rule", False) or any(
        map(_has_access_rule, dependant.dependencies)
    )


def check_every_api_has_a_rule(app: FastAPI) -> None:
    open_apis = [r.path for r in app.routes if isinstance(r, APIRoute) and not _has_access_rule(r.dependant)]
    if open_apis:
        raise RuntimeError(f"These APIs do not say who may use them: {', '.join(open_apis)}")
