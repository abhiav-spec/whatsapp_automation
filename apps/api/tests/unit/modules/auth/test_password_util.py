import asyncio

import pytest

from modules.auth.constants.session_constants import MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH
from modules.auth.utils.password_util import hash_password, password_matches, password_problem

PASSWORD = "correct horse battery"


def test_hash_uses_argon2id_and_hides_the_password():
    saved = asyncio.run(hash_password(PASSWORD))
    assert saved.startswith("$argon2id$")
    assert PASSWORD not in saved


def test_the_same_password_gets_different_hashes():
    first, second = asyncio.run(hash_password(PASSWORD)), asyncio.run(hash_password(PASSWORD))
    assert first != second
    assert asyncio.run(password_matches(first, PASSWORD))
    assert asyncio.run(password_matches(second, PASSWORD))


@pytest.mark.parametrize("wrong", ["", "Correct horse battery", PASSWORD + " ", "x"])
def test_a_wrong_password_does_not_match(wrong):
    assert not asyncio.run(password_matches(asyncio.run(hash_password(PASSWORD)), wrong))


@pytest.mark.parametrize("saved", [None, "", "not a hash"])
def test_a_missing_or_broken_hash_never_matches(saved):
    assert not asyncio.run(password_matches(saved, PASSWORD))
    assert not asyncio.run(password_matches(saved, "no account has this password"))


@pytest.mark.parametrize(
    ("password", "allowed"),
    [
        ("abcdefghijk", False),  # 11
        ("abcdefghijkl", True),  # 12
        ("abcdefgh" * 16, True),  # 128
        ("abcdefgh" * 16 + "a", False),  # 129
        ("aaaaaaaaaaaaaaaa", False),
        ("abababababababab", False),
        ("Someone@Example.com", False),
        ("पासवर्ड बहुत लंबा है", True),
    ],
)
def test_rules_for_a_new_password(password, allowed):
    assert (password_problem(password, "someone@example.com") is None) is allowed


def test_the_limits_did_not_change_by_accident():
    assert (MIN_PASSWORD_LENGTH, MAX_PASSWORD_LENGTH) == (12, 128)
