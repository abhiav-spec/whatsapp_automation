"""CSRF token, rate limit, access rules, settings and safe logs."""

import logging
from uuid import uuid4

import pytest
from fastapi import Depends, FastAPI
from pydantic import ValidationError

from core.cli import create_secrets
from core.server import create_app
from shared.errors.app_errors import TooManyRequests
from shared.logger.logger import SafeFormatter
from shared.middleware import rate_limit
from shared.middleware.rate_limit import RateLimiter
from shared.middleware.require_role import check_every_api_has_a_rule, public, require_role
from shared.utils.csrf_util import csrf_token_for, csrf_token_matches
from shared.utils.token_util import new_token

SECRET = "s" * 50


def test_csrf_token_belongs_to_one_session():
    session = uuid4()
    token = csrf_token_for(session, SECRET)
    assert csrf_token_matches(token, session, SECRET)
    assert not csrf_token_matches(token, uuid4(), SECRET)
    assert not csrf_token_matches(token, session, "x" * 50)
    for wrong in (None, "", "é", token[:-1]):
        assert not csrf_token_matches(wrong, session, SECRET)


def test_random_tokens_are_long_and_never_repeat():
    tokens = {new_token() for _ in range(1000)}
    assert len(tokens) == 1000
    assert min(map(len, tokens)) >= 43  # 256 bits


def test_rate_limit_counts_each_key_and_opens_again(monkeypatch):
    now = 1000.0
    monkeypatch.setattr(rate_limit, "monotonic", lambda: now)
    limiter = RateLimiter()
    for _ in range(3):
        limiter.check("a", limit=3, seconds=60)
    with pytest.raises(TooManyRequests):
        limiter.check("a", limit=3, seconds=60)
    limiter.check("b", limit=3, seconds=60)
    now += 60
    limiter.check("a", limit=3, seconds=60)


def test_the_app_does_not_start_with_an_unprotected_api():
    app = FastAPI()
    app.add_api_route("/public", lambda: "", dependencies=[Depends(public)])
    check_every_api_has_a_rule(app)
    app.add_api_route("/forgotten", lambda: "")
    with pytest.raises(RuntimeError, match="/forgotten"):
        check_every_api_has_a_rule(app)


def test_a_role_rule_needs_a_role():
    with pytest.raises(ValueError, match="role"):
        require_role()


@pytest.mark.parametrize(
    "wrong",
    [
        {"jwt_secret": "tiny-value"},
        {"otp_encryption_key": "not a key"},
        {"database_url": "sqlite:///x.db"},
        {"environment": "production"},  # the portal addresses are not https
    ],
)
def test_unsafe_settings_stop_the_app(new_settings, wrong):
    with pytest.raises(ValidationError) as error:
        new_settings(**wrong)
    assert "tiny-value" not in str(error.value) and "not a key" not in str(error.value)


def test_the_test_page_is_off_in_production(new_settings):
    app = create_app(
        new_settings(
            environment="production",
            admin_portal_origin="https://admin.example.com",
            staff_portal_origin="https://staff.example.com",
        )
    )
    assert (app.docs_url, app.redoc_url, app.openapi_url) == (None, None, None)


def test_logs_hide_phones_and_database_rows():
    error = ValueError("wrong\nDETAIL:  Failing row contains (asha@example.com, hash)")
    record = logging.LogRecord("x", 40, "", 0, "sent to +91 98765 43210", None, (ValueError, error, None))
    line = SafeFormatter().format(record)
    assert "3210" in line
    assert "98765" not in line and "asha@example.com" not in line


def test_create_secrets_fills_blanks_and_keeps_values(tmp_path):
    env = tmp_path / ".env"
    env.write_text("DATABASE_URL=\nJWT_SECRET= # [required]\nPHONE_HASH_SECRET=keep-me\n")
    create_secrets(env)
    first = env.read_text()
    create_secrets(env)
    assert env.read_text() == first
    values = dict(line.split("=", 1) for line in first.splitlines())
    assert values["PHONE_HASH_SECRET"] == "keep-me"
    assert values["DATABASE_URL"] == ""
    assert len(values["JWT_SECRET"]) >= 43
    assert values["OTP_ENCRYPTION_KEY"]
    assert len(values["WEBHOOK_VERIFY_TOKEN"]) >= 43
    assert env.stat().st_mode & 0o077 == 0  # only the owner can read it
