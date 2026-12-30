"""Change your own password, and the reset commands on the server."""

import asyncio

import pytest
from factories import NEW_PASSWORD, PASSWORD, error_code, save_user
from sqlalchemy.ext.asyncio import AsyncSession

from core.admin_commands import create_first_admin, reset_otp, reset_password
from shared.constants.roles import Role
from shared.database.engine import create_engine
from shared.errors.app_errors import NotFound, RuleBroken


def change(browser, old=PASSWORD, new=NEW_PASSWORD):
    return browser.post("/auth/change-password", {"current_password": old, "new_password": new})


@pytest.fixture
def browser(db, open_browser):
    save_user(db, temporary=True)
    browser = open_browser("staff")
    browser.login("staff@example.com")
    return browser


@pytest.fixture
def on_server(app, db):
    """Run a command the way the server's terminal does."""

    def run(command, *values):
        async def work():
            engine = create_engine(app.state.settings.sqlalchemy_url)
            try:
                async with AsyncSession(engine) as session:
                    await command(session, *values)
            finally:
                await engine.dispose()

        asyncio.run(work())

    return run


def test_only_the_new_password_works_after_a_change(db, browser, open_browser):
    before = db.one("select password_hash from users")
    assert change(browser).status_code == 204
    after = db.one("select password_hash from users")
    assert after != before
    assert NEW_PASSWORD not in after
    assert open_browser("staff").login("staff@example.com", PASSWORD).status_code == 401
    assert open_browser("staff").login("staff@example.com", NEW_PASSWORD).status_code == 200


def test_a_change_ends_the_other_logins(browser, open_browser):
    other = open_browser("staff")
    other.login("staff@example.com")
    change(browser)
    assert browser.is_logged_in()
    assert not other.is_logged_in()
    assert other.post("/auth/refresh").status_code == 401


def test_a_change_opens_the_other_apis(browser):
    assert browser.get("/test/staff-only").status_code == 403
    change(browser)
    assert browser.get("/test/staff-only").status_code == 200


@pytest.mark.parametrize(
    ("old", "new", "code"),
    [
        ("wrong password", NEW_PASSWORD, "wrong_password"),
        (PASSWORD, PASSWORD, "password_not_allowed"),
        (PASSWORD, "short", "password_not_allowed"),
        (PASSWORD, "a" * 20, "password_not_allowed"),
        (PASSWORD, "staff@example.com", "password_not_allowed"),
        (PASSWORD, "x" * 129, "wrong_input"),
        ("", NEW_PASSWORD, "wrong_input"),
    ],
)
def test_a_refused_change_keeps_the_old_password(db, browser, old, new, code):
    before = db.one("select password_hash from users")
    answer = change(browser, old, new)
    assert (answer.status_code, error_code(answer)) == (422, code)
    assert db.one("select password_hash from users") == before


def test_a_change_needs_a_login_and_the_csrf_token(browser, open_browser):
    assert change(open_browser("staff")).status_code == 401
    browser.csrf = ""
    assert change(browser).status_code == 403


def test_guessing_the_current_password_is_limited(browser):
    assert [change(browser, "wrong password").status_code for _ in range(6)] == [422] * 5 + [429]


def test_only_the_first_admin_is_created_on_the_server(db, on_server):
    on_server(create_first_admin, "Asha", "asha@example.com", PASSWORD)
    assert db.rows("select role::text, must_change_password from users") == [("admin", False)]
    with pytest.raises(RuleBroken, match="already exists"):
        on_server(create_first_admin, "Ravi", "ravi@example.com", PASSWORD)
    assert db.one("select count(*) from users") == 1


@pytest.mark.parametrize("password", ["short", "a" * 20, "asha@example.com"])
def test_the_first_admin_needs_a_good_password(db, on_server, password):
    with pytest.raises(RuleBroken):
        on_server(create_first_admin, "Asha", "asha@example.com", password)
    assert db.one("select count(*) from users") == 0


def test_a_reset_ends_every_login_and_needs_a_new_password(db, browser, on_server, open_browser):
    db.rows("update users set locked_until = now() + interval '5 minutes'")
    on_server(reset_password, "staff@example.com", NEW_PASSWORD)
    assert not browser.is_logged_in()
    assert browser.post("/auth/refresh").status_code == 401
    assert open_browser("staff").login("staff@example.com", PASSWORD).status_code == 401
    answer = open_browser("staff").login("staff@example.com", NEW_PASSWORD)
    assert answer.json()["session"]["must_change_password"] is True


def test_a_password_reset_keeps_otp(db, on_server, open_browser):
    save_user(db, Role.ADMIN)
    browser = open_browser("admin")
    browser.login("admin@example.com")
    browser.set_up_otp()
    waiting = open_browser("admin")
    waiting.login("admin@example.com")
    on_server(reset_password, "admin@example.com", NEW_PASSWORD)
    assert waiting.post("/auth/otp/verify", {"code": "123456"}).status_code == 401
    assert open_browser("admin").login("admin@example.com", NEW_PASSWORD).json()["next"] == "enter_otp"


def test_an_otp_reset_starts_the_setup_again(db, on_server, open_browser):
    save_user(db, Role.ADMIN)
    browser = open_browser("admin")
    browser.login("admin@example.com")
    browser.set_up_otp()
    on_server(reset_otp, "admin@example.com")
    assert not browser.is_logged_in()
    assert db.one("select count(*) from recovery_codes") == 0
    assert open_browser("admin").login("admin@example.com").json()["next"] == "set_up_otp"


def test_a_reset_needs_a_known_email(db, on_server):
    for command, values in ((reset_password, (NEW_PASSWORD,)), (reset_otp, ())):
        with pytest.raises(NotFound):
            on_server(command, "nobody@example.com", *values)
