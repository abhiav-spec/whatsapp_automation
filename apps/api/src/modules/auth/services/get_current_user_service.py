"""Describe a login for the portal."""

from modules.auth.constants.session_constants import ACCESS_TOKEN_LIFETIME
from modules.auth.dto.get_current_user_dto import SessionDto, UserDto
from shared.config.settings import Settings
from shared.middleware.authenticate import CurrentUser
from shared.utils.csrf_util import csrf_token_for


def describe_login(user: CurrentUser, settings: Settings) -> SessionDto:
    return SessionDto(
        user=UserDto(id=user.id, name=user.name, email=user.email, role=user.role),
        must_change_password=user.must_change_password,
        csrf_token=csrf_token_for(user.session_id, settings.jwt_secret.get_secret_value()),
        access_token_seconds=int(ACCESS_TOKEN_LIFETIME.total_seconds()),
    )
