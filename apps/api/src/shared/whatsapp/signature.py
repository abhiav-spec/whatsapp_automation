"""Check a webhook is from Meta."""

import hashlib
import hmac


def is_from_meta(body: bytes, signature: str | None, app_secret: str) -> bool:
    """body must be exactly what arrived. JSON that was read and written again has another signature."""
    expected = "sha256=" + hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), (signature or "").encode(errors="replace"))
