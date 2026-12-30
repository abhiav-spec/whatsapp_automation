"""The CSRF token. It is worked out from the session, so it does not need to be stored."""

import hashlib
import hmac
from uuid import UUID


def csrf_token_for(session_id: UUID, secret: str) -> str:
    return hmac.new(secret.encode(), f"csrf:{session_id}".encode(), hashlib.sha256).hexdigest()


def csrf_token_matches(sent: str | None, session_id: UUID, secret: str) -> bool:
    return hmac.compare_digest((sent or "").encode(), csrf_token_for(session_id, secret).encode())
