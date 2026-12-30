import base64
import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest

from shared.constants.roles import Role
from shared.utils.access_token_util import create_access_token, read_access_token

SECRET = "s" * 50
USER, SESSION = uuid4(), uuid4()
MINUTES = timedelta(minutes=15)


def claims(**changes) -> dict:
    now = datetime.now(UTC)
    values = {
        "iss": "whatsapp-automation",
        "aud": "staff",
        "sub": str(USER),
        "sid": str(SESSION),
        "iat": now,
        "exp": now + MINUTES,
    }
    return {name: value for name, value in {**values, **changes}.items() if value is not None}


def read(token: str):
    return read_access_token(token, Role.STAFF, SECRET)


def sign(**changes) -> str:
    return jwt.encode(claims(**changes), SECRET, algorithm="HS256")


def test_a_genuine_token_is_read():
    token = read(create_access_token(USER, SESSION, Role.STAFF, SECRET, MINUTES))
    assert (token.user_id, token.session_id) == (USER, SESSION)
    assert read(sign()) is not None  # so the refusals below are for the right reason


@pytest.mark.parametrize("token", ["", "x", "a.b", "a.b.c", "a.b.c.d", "é", "Bearer x", "." * 5000])
def test_text_that_is_not_a_token_is_refused(token):
    assert read(token) is None


@pytest.mark.parametrize("missing", ["iss", "aud", "sub", "sid", "iat", "exp"])
def test_every_claim_is_needed(missing):
    assert read(sign(**{missing: None})) is None


@pytest.mark.parametrize(
    "changes",
    [
        {"exp": datetime.now(UTC) - timedelta(seconds=1)},
        {"iat": datetime.now(UTC) + timedelta(hours=1), "exp": datetime.now(UTC) + timedelta(hours=2)},
        {"iss": "someone-else"},
        {"aud": "admin"},
        {"sub": "not-an-id"},
        {"sub": ""},
        {"sid": "not-an-id"},
        {"sid": 5},
        {"exp": "soon"},
    ],
    ids=[
        "expired",
        "from the future",
        "issuer",
        "other portal",
        "user",
        "no user",
        "session",
        "number",
        "exp",
    ],
)
def test_a_wrong_claim_is_refused(changes):
    assert read(sign(**changes)) is None


def test_another_key_is_refused():
    assert read(jwt.encode(claims(), "x" * 50, algorithm="HS256")) is None


def test_a_changed_token_is_refused():
    head, _, signature = sign().split(".")
    now = int(datetime.now(UTC).timestamp())
    body = json.dumps(claims(sub=str(uuid4()), iat=now, exp=now + 900)).encode()
    changed = base64.urlsafe_b64encode(body).rstrip(b"=").decode()
    assert read(f"{head}.{changed}.{signature}") is None


@pytest.mark.parametrize("algorithm", ["HS384", "HS512"])
def test_another_algorithm_is_refused(algorithm):
    assert read(jwt.encode(claims(), "s" * 64, algorithm=algorithm)) is None
    assert read(jwt.encode(claims(), SECRET.ljust(64, "s"), algorithm=algorithm)) is None


@pytest.mark.parametrize("name", ["none", "None", "NONE"])
def test_an_unsigned_token_is_refused(name):
    unsigned = jwt.encode(claims(), None, algorithm="none")
    header = base64.urlsafe_b64encode(json.dumps({"alg": name, "typ": "JWT"}).encode()).rstrip(b"=").decode()
    assert read(unsigned) is None
    assert read(f"{header}.{unsigned.split('.')[1]}.") is None


def test_the_token_holds_nothing_private():
    token = create_access_token(USER, SESSION, Role.STAFF, SECRET, MINUTES)
    assert set(jwt.decode(token, options={"verify_signature": False})) == {
        "iss",
        "aud",
        "sub",
        "sid",
        "iat",
        "exp",
    }
