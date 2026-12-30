"""Scramble a number, so an erased person who said STOP is still recognised."""

import hashlib
import hmac


def hash_phone(phone: str, secret: str) -> bytes:
    # The key matters: without it, anyone could hash every possible number and compare.
    return hmac.new(secret.encode(), phone.encode(), hashlib.sha256).digest()
