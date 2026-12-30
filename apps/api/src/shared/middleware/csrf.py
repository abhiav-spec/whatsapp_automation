"""Stops other websites from sending requests in the user's name."""

from fastapi import Request

from shared.config.settings import Settings
from shared.errors.app_errors import NotAllowed
from shared.middleware.authenticate import CurrentUser
from shared.middleware.portal import SAFE_METHODS
from shared.utils.csrf_util import csrf_token_matches


def check_csrf(request: Request, sent: str | None, user: CurrentUser, settings: Settings) -> None:
    if request.method in SAFE_METHODS:
        return
    if not csrf_token_matches(sent, user.session_id, settings.jwt_secret.get_secret_value()):
        raise NotAllowed(code="csrf_failed")
