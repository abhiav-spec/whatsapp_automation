from concurrent.futures import ThreadPoolExecutor

import pytest
from factories import save_user

from shared.constants.roles import Role
from shared.utils.token_util import hash_token


@pytest.fixture
def browser(db, open_browser):
    save_user(db)
    browser = open_browser("staff")
    browser.login("staff@example.com")
    return browser


@pytest.fixture
def send(open_browser):
    """Send one refresh token from a browser that has no other cookies."""

    def send_token(token, portal="staff"):
        other = open_browser(portal)
        other.http.headers["Cookie"] = f"{portal}_refresh={token}"
        return other.post("/auth/refresh")

    return send_token


def make_used_tokens_older(db, seconds):
    db.rows("update refresh_tokens set used_at = used_at - %s * interval '1 second'", seconds)


def test_refresh_gives_new_tokens(browser):
    old = browser.cookie("refresh")
    assert browser.post("/auth/refresh").status_code == 200
    assert browser.cookie("refresh") != old
    assert browser.is_logged_in()


def test_refresh_works_after_the_access_token_is_gone(browser):
    browser.http.cookies.delete("staff_access")
    assert not browser.is_logged_in()
    assert browser.post("/auth/refresh").status_code == 200
    assert browser.is_logged_in()


def test_only_a_hash_is_stored(db, browser):
    token = browser.cookie("refresh")
    saved = bytes(db.one("select token_hash from refresh_tokens"))
    assert saved == hash_token(token)
    assert token.encode() not in saved


def test_the_token_is_not_in_the_answer(browser):
    text = browser.post("/auth/refresh").text
    assert browser.cookie("refresh") not in text
    assert browser.cookie("access") not in text


def test_an_old_token_used_later_ends_the_login(db, browser, send):
    old = browser.cookie("refresh")
    browser.post("/auth/refresh")
    make_used_tokens_older(db, 11)
    assert send(old).status_code == 401
    assert not browser.is_logged_in()
    assert browser.post("/auth/refresh").status_code == 401  # the newest token stops too
    assert db.one("select count(*) from alerts where alert_key like 'refresh_reused%%'") == 1


def test_reuse_ends_only_that_login(db, browser, send, open_browser):
    other = open_browser("staff")
    other.login("staff@example.com")
    old = browser.cookie("refresh")
    browser.post("/auth/refresh")
    make_used_tokens_older(db, 11)
    send(old)
    assert other.is_logged_in()


def test_two_tabs_may_refresh_together(db, browser, send):
    old = browser.cookie("refresh")
    browser.post("/auth/refresh")
    make_used_tokens_older(db, 5)
    assert send(old).status_code == 200
    assert browser.is_logged_in()


def test_many_refreshes_at_once_are_safe(db, browser, send):
    token = browser.cookie("refresh")
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda _: send(token).status_code, range(8)))
    assert results == [200] * 8
    assert db.one("select count(*) from user_sessions") == 1


@pytest.mark.parametrize("token", ["", "made-up", "x" * 5000, "a.b.c"])
def test_a_made_up_token_is_refused(send, token):
    assert send(token).status_code == 401


def test_a_missing_token_is_refused(open_browser):
    assert open_browser("staff").post("/auth/refresh").status_code == 401


def test_the_two_tokens_cannot_be_swapped(browser, send, open_browser):
    assert send(browser.cookie("access")).status_code == 401
    other = open_browser("staff")
    other.http.headers["Cookie"] = f"staff_access={browser.cookie('refresh')}"
    assert not other.is_logged_in()


def test_a_staff_token_does_not_work_in_the_admin_portal(browser, send):
    assert send(browser.cookie("refresh"), portal="admin").status_code == 401
    assert browser.post("/auth/refresh").status_code == 200


def test_an_expired_token_is_refused(db, browser):
    db.rows(
        "update refresh_tokens set created_at = now() - interval '9 hours',"
        " expires_at = now() - interval '1 second'"
    )
    assert browser.post("/auth/refresh").status_code == 401


def test_refreshing_never_extends_the_longest_login(db, browser):
    db.rows("update user_sessions set expires_at = now() + interval '20 minutes'")
    assert browser.post("/auth/refresh").status_code == 200
    latest = db.one("select max(expires_at) from refresh_tokens where used_at is null")
    assert latest <= db.one("select expires_at from user_sessions")


@pytest.mark.parametrize("change", ["is_active = false", "role = 'admin'"])
def test_a_changed_account_cannot_refresh(db, browser, change):
    db.rows(f"update users set {change}")  # noqa: S608 - fixed text from this file
    assert browser.post("/auth/refresh").status_code == 401


@pytest.mark.parametrize(("role", "idle", "longest"), [(Role.STAFF, 8, 168), (Role.ADMIN, 1, 12)])
def test_login_times_for_each_role(db, open_browser, role, idle, longest):
    user = save_user(db, role, email="times@example.com")
    browser = open_browser(role)
    browser.login(user.email)
    if role is Role.ADMIN:
        browser.set_up_otp()
    hours = "select extract(epoch from expires_at - created_at) / 3600 from "
    assert float(db.one(hours + "refresh_tokens")) == pytest.approx(idle, abs=0.01)
    assert float(db.one(hours + "user_sessions")) == pytest.approx(longest, abs=0.01)
