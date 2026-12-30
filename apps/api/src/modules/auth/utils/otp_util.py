"""6-digit codes from an authenticator app (TOTP, RFC 6238) and recovery codes."""

import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote, urlencode

from cryptography.fernet import Fernet, InvalidToken

STEP_SECONDS = 30
DIGITS = 6
APP_NAME = "WhatsApp Marketing"


def new_otp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode()


def otp_uri(secret: str, email: str) -> str:
    """The text inside the QR code."""
    label = quote(f"{APP_NAME}:{email}")
    return f"otpauth://totp/{label}?" + urlencode({"secret": secret, "issuer": APP_NAME}, quote_via=quote)


def code_for_step(secret: str, step: int) -> str:
    # Authenticator apps use SHA-1 here. It is safe for this use.
    digest = hmac.new(base64.b32decode(secret), struct.pack(">Q", step), hashlib.sha1).digest()
    start = digest[-1] & 0x0F
    number = struct.unpack(">I", digest[start : start + 4])[0] & 0x7FFFFFFF
    return str(number % 10**DIGITS).zfill(DIGITS)


def matching_step(secret: str, code: str, last_used_step: int | None, now: float | None = None) -> int | None:
    """Return the time step the code belongs to, or None if it is wrong, old or already used."""
    current = int((time.time() if now is None else now) // STEP_SECONDS)
    found = None
    for step in (current - 1, current, current + 1):
        if hmac.compare_digest(code_for_step(secret, step).encode(), code.encode()):
            found = step
    if found is None or (last_used_step is not None and found <= last_used_step):
        return None
    return found


def encrypt_secret(secret: str, key: str) -> bytes:
    return Fernet(key).encrypt(secret.encode())


def decrypt_secret(encrypted: bytes, key: str) -> str:
    try:
        return Fernet(key).decrypt(encrypted).decode()
    except InvalidToken:
        raise RuntimeError("OTP_ENCRYPTION_KEY does not match the saved OTP secrets") from None


def new_recovery_code() -> str:
    text = base64.b32encode(secrets.token_bytes(10)).decode()
    return "-".join(text[i : i + 4] for i in range(0, 16, 4))


def clean_code(code: str) -> str:
    return "".join(ch for ch in code.upper() if ch.isascii() and ch.isalnum())


def hash_recovery_code(code: str) -> bytes:
    return hashlib.sha256(clean_code(code).encode()).digest()
