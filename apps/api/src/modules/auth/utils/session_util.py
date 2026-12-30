"""Create and clear the login cookies."""

from datetime import UTC, datetime

from fastapi import Response

from modules.auth.constants.session_constants import ACCESS_TOKEN_LIFETIME, CHALLENGE_LIFETIME
from shared.config.settings import Settings
from shared.constants.cookies import API_PATH, AUTH_PATH, access_cookie, challenge_cookie, refresh_cookie
from shared.constants.roles import Role


def _set(response: Response, settings: Settings, name: str, value: str, path: str, seconds: int) -> None:
    response.set_cookie(
        name,
        value,
        max_age=seconds,
        path=path,
        httponly=True,  # page code cannot read it
        secure=settings.is_production,  # HTTPS only
        samesite="strict",  # other websites cannot send it
    )


def _clear(response: Response, settings: Settings, name: str, path: str) -> None:
    response.delete_cookie(name, path=path, httponly=True, secure=settings.is_production, samesite="strict")


def set_login_cookies(
    response: Response,
    settings: Settings,
    portal: Role,
    access: str,
    refresh: str,
    refresh_expires_at: datetime,
) -> None:
    refresh_seconds = max(1, int((refresh_expires_at - datetime.now(UTC)).total_seconds()))
    access_seconds = int(ACCESS_TOKEN_LIFETIME.total_seconds())
    _set(response, settings, access_cookie(portal), access, API_PATH, access_seconds)
    _set(response, settings, refresh_cookie(portal), refresh, AUTH_PATH, refresh_seconds)
    _clear(response, settings, challenge_cookie(portal), AUTH_PATH)


def set_challenge_cookie(response: Response, settings: Settings, portal: Role, token: str) -> None:
    seconds = int(CHALLENGE_LIFETIME.total_seconds())
    _set(response, settings, challenge_cookie(portal), token, AUTH_PATH, seconds)


def clear_login_cookies(response: Response, settings: Settings, portal: Role) -> None:
    _clear(response, settings, access_cookie(portal), API_PATH)
    _clear(response, settings, refresh_cookie(portal), AUTH_PATH)
    _clear(response, settings, challenge_cookie(portal), AUTH_PATH)
