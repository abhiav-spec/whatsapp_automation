"""Create and read the 15-minute access token."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt

from shared.constants.roles import Role

ALGORITHM = "HS256"
ISSUER = "whatsapp-automation"


@dataclass(frozen=True)
class AccessToken:
    user_id: UUID
    session_id: UUID


def create_access_token(
    user_id: UUID, session_id: UUID, portal: Role, secret: str, lifetime: timedelta
) -> str:
    now = datetime.now(UTC)
    claims = {"iss": ISSUER, "aud": portal.value, "sub": str(user_id), "sid": str(session_id)}
    return jwt.encode({**claims, "iat": now, "exp": now + lifetime}, secret, algorithm=ALGORITHM)


def read_access_token(token: str, portal: Role, secret: str) -> AccessToken | None:
    """Return None for anything that is not a genuine, current token of this portal."""
    try:
        claims = jwt.decode(
            token,
            secret,
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            audience=portal.value,
            options={"require": ["exp", "iat", "iss", "aud", "sub", "sid"]},
        )
        return AccessToken(UUID(claims["sub"]), UUID(claims["sid"]))
    except (jwt.InvalidTokenError, ValueError, TypeError, AttributeError):
        return None
