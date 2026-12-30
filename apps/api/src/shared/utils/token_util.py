"""Random tokens. Only their hash is ever stored."""

import hashlib
import secrets


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> bytes:
    # A plain hash is enough because these tokens are long and random, unlike passwords.
    return hashlib.sha256(token.encode()).digest()
