"""Cookie names and paths. Each portal has its own cookies."""

from shared.constants.roles import Role

API_PATH = "/api/v1"
AUTH_PATH = f"{API_PATH}/auth"


def access_cookie(portal: Role) -> str:
    return f"{portal.value}_access"


def refresh_cookie(portal: Role) -> str:
    return f"{portal.value}_refresh"


def challenge_cookie(portal: Role) -> str:
    return f"{portal.value}_challenge"
