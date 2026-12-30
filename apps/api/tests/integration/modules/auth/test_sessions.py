"""Logout, sessions, and forged access tokens sent to the real API."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from factories import save_user

from shared.constants.roles import Role
from shared.utils.access_token_util import create_access_token

MINUTES = timedelta(minutes=15)


@pytest.fixture
def user(db):
    return save_user(db)


@pytest.fixture
def log_in(user, open_browser):
    def start():
        browser = open_browser("staff")
        assert browser.login(user.email).status_code == 200
        return browser

    return start


@pytest.fixture
def me_with(open_browser):
    def send(token, portal="staff"):
        browser = open_browser(portal)
        browser.http.headers["Cookie"] = f"{portal}_access={token}"
        return browser.get("/auth/me").status_code

    return send


@pytest.fixture
def secret(app):
    return app.state.settings.jwt_secret.get_secret_value()


def test_logout_ends_the_login(log_in, me_with, open_browser):
    browser = log_in()
    access, refresh = browser.cookie("access"), browser.cookie("refresh")
    assert browser.post("/auth/logout").status_code == 204
    assert not browser.http.cookies
    assert me_with(access) == 401  # a copy of the token is dead too
    other = open_browser("staff")
    other.http.headers["Cookie"] = f"staff_refresh={refresh}"
    assert other.post("/auth/refresh").status_code == 401


def test_logout_leaves_other_logins_open(log_in):
    first, second = log_in(), log_in()
    first.post("/auth/logout")
    assert not first.is_logged_in()
    assert second.is_logged_in()


def test_logout_twice_is_fine(db, log_in):
    browser = log_in()
    refresh = browser.cookie("refresh")
    browser.post("/auth/logout")
    browser.http.headers["Cookie"] = f"staff_refresh={refresh}"
    assert browser.post("/auth/logout").status_code == 204
    assert db.one("select count(*) from audit_logs where action like '%%logout%%'") == 1


@pytest.mark.parametrize("cookie", ["", "staff_access=x; staff_refresh=y"])
def test_logout_without_a_real_login_changes_nothing(log_in, open_browser, cookie):
    browser = log_in()
    other = open_browser("staff")
    other.http.headers["Cookie"] = cookie
    assert other.post("/auth/logout").status_code == 204
    assert browser.is_logged_in()


def test_logout_cannot_cross_portals(log_in, open_browser):
    browser = log_in()
    other = open_browser("admin")
    other.http.headers["Cookie"] = f"admin_refresh={browser.cookie('refresh')}"
    other.post("/auth/logout")
    assert browser.is_logged_in()


def test_a_genuine_token_is_accepted(log_in, me_with):
    assert me_with(log_in().cookie("access")) == 200


def test_no_token_or_an_authorization_header_is_refused(log_in, open_browser):
    token = log_in().cookie("access")
    browser = open_browser("staff")
    assert browser.get("/auth/me").status_code == 401
    for header in (f"Bearer {token}", "Bearer", "Basic x", token):  # only cookies are read
        assert browser.get("/auth/me", headers={"Authorization": header}).status_code == 401


def test_forged_tokens_are_refused(db, user, log_in, me_with, secret):
    log_in()
    session = db.one("select id from user_sessions")
    now = datetime.now(UTC)
    claims = {"iss": "whatsapp-automation", "aud": "staff", "sub": str(user.id), "sid": str(session)}
    claims |= {"iat": now, "exp": now + MINUTES}
    assert me_with(jwt.encode(claims, secret, "HS256")) == 200  # so only the change below is refused
    assert me_with(jwt.encode(claims, "x" * 50, "HS256")) == 401
    assert me_with(jwt.encode(claims, None, "none")) == 401
    assert me_with(jwt.encode({**claims, "exp": now - timedelta(seconds=1)}, secret, "HS256")) == 401
    assert me_with("not.a.token") == 401


def test_a_token_cannot_name_another_user(db, log_in, me_with, secret):
    log_in()
    other = save_user(db, email="other@example.com")
    session = db.one("select id from user_sessions")
    assert me_with(create_access_token(other.id, session, Role.STAFF, secret, MINUTES)) == 401
    assert me_with(create_access_token(other.id, uuid4(), Role.STAFF, secret, MINUTES)) == 401


def test_a_staff_token_does_not_work_in_the_admin_portal(db, user, log_in, me_with, secret):
    assert me_with(log_in().cookie("access"), portal="admin") == 401
    session = db.one("select id from user_sessions")
    # Even with our own key, the session belongs to the Staff portal.
    assert me_with(create_access_token(user.id, session, Role.ADMIN, secret, MINUTES), portal="admin") == 401


def test_an_expired_session_is_refused(db, log_in):
    browser = log_in()
    db.rows(
        "update user_sessions set created_at = now() - interval '8 days',"
        " expires_at = now() - interval '1 second'"
    )
    assert not browser.is_logged_in()
    assert browser.post("/auth/refresh").status_code == 401


@pytest.mark.parametrize("change", ["is_active = false", "role = 'admin'"])
def test_a_changed_account_loses_access_at_once(db, log_in, change):
    browser = log_in()
    db.rows(f"update users set {change}")  # noqa: S608 - fixed text from this file
    assert not browser.is_logged_in()
