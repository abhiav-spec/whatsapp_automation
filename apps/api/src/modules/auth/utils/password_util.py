"""Argon2id hash and check. Both are slow on purpose, so they run in a separate thread."""

import asyncio
from functools import lru_cache

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from modules.auth.constants.session_constants import MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH

_hasher = PasswordHasher()


@lru_cache
def _hash_of_nothing() -> str:
    return _hasher.hash("no account has this password")


def _matches(password_hash: str | None, password: str) -> bool:
    try:
        # Without an account, the same work is still done, so the time taken gives no hint.
        if password_hash is None:
            _hasher.verify(_hash_of_nothing(), password)
            return False
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


async def hash_password(password: str) -> str:
    return await asyncio.to_thread(_hasher.hash, password)


async def password_matches(password_hash: str | None, password: str) -> bool:
    return await asyncio.to_thread(_matches, password_hash, password)


def needs_new_hash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


def password_problem(password: str, email: str) -> str | None:
    """Return why a new password is not allowed, or None if it is fine."""
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"The password needs at least {MIN_PASSWORD_LENGTH} characters."
    if len(password) > MAX_PASSWORD_LENGTH:
        return f"The password can have at most {MAX_PASSWORD_LENGTH} characters."
    if len(set(password)) < 5:
        return "The password repeats too few characters."
    if password.strip().lower() == email:
        return "The password cannot be the same as the email."
    return None
