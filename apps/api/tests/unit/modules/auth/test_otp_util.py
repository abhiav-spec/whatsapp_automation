import base64

import pytest
from cryptography.fernet import Fernet

from modules.auth.utils.otp_util import (
    clean_code,
    code_for_step,
    decrypt_secret,
    encrypt_secret,
    hash_recovery_code,
    matching_step,
    new_otp_secret,
    new_recovery_code,
    otp_uri,
)

# The published test values of RFC 6238
RFC_SECRET = base64.b32encode(b"12345678901234567890").decode()


@pytest.mark.parametrize(
    ("seconds", "code"),
    [
        (59, "287082"),
        (1111111109, "081804"),
        (1111111111, "050471"),
        (1234567890, "005924"),
        (2000000000, "279037"),
        (20000000000, "353130"),
    ],
)
def test_codes_match_the_standard(seconds, code):
    assert code_for_step(RFC_SECRET, seconds // 30) == code


@pytest.mark.parametrize(("steps", "accepted"), [(-2, False), (-1, True), (0, True), (1, True), (2, False)])
def test_a_code_works_only_around_its_own_time(steps, accepted):
    now = 1_000_000_000
    code = code_for_step(RFC_SECRET, now // 30 + steps)
    assert (matching_step(RFC_SECRET, code, None, now) is not None) is accepted


def test_a_used_or_older_code_is_refused():
    now = 1_000_000_000
    step = now // 30
    assert matching_step(RFC_SECRET, code_for_step(RFC_SECRET, step), step, now) is None
    assert matching_step(RFC_SECRET, code_for_step(RFC_SECRET, step - 1), step, now) is None
    assert matching_step(RFC_SECRET, code_for_step(RFC_SECRET, step + 1), step, now) == step + 1


def test_every_secret_is_different_and_long():
    secrets = {new_otp_secret() for _ in range(50)}
    assert len(secrets) == 50
    assert all(len(base64.b32decode(secret)) == 20 for secret in secrets)


def test_the_secret_is_encrypted_and_needs_the_right_key():
    key = Fernet.generate_key().decode()
    encrypted = encrypt_secret(RFC_SECRET, key)
    assert RFC_SECRET.encode() not in encrypted
    assert decrypt_secret(encrypted, key) == RFC_SECRET
    with pytest.raises(RuntimeError, match="OTP_ENCRYPTION_KEY"):
        decrypt_secret(encrypted, Fernet.generate_key().decode())


def test_the_qr_text_is_escaped():
    uri = otp_uri(RFC_SECRET, "a&secret=x@example.com")
    assert uri.count("secret=") == 1


def test_recovery_codes_can_be_typed_loosely():
    code = new_recovery_code()
    assert len(clean_code(code)) == 16
    assert hash_recovery_code(code) == hash_recovery_code(code.lower().replace("-", " "))
