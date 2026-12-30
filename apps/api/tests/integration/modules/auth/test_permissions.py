"""Roles, portals, CSRF and the temporary password."""

import pytest
from factories import ORIGINS, error_code, save_user

from shared.constants.roles import Role


@pytest.fixture
def staff(db, open_browser):
    save_user(db)
    browser = open_browser("staff")
    browser.login("staff@example.com")
    return browser


@pytest.fixture
def admin(db, open_browser):
    save_user(db, Role.ADMIN)
    browser = open_browser("admin")
    browser.login("admin@example.com")
    browser.set_up_otp()
    return browser


def test_each_role_uses_only_its_own_apis(staff, admin):
    assert staff.get("/test/staff-only").status_code == 200
    assert admin.get("/test/admin-only").status_code == 200
    for browser, path in ((staff, "/test/admin-only"), (admin, "/test/staff-only")):
        answer = browser.get(path)
        assert (answer.status_code, error_code(answer)) == (403, "not_allowed")


def test_nobody_uses_a_protected_api_without_a_login(open_browser):
    for portal in ("admin", "staff"):
        for role in ("admin", "staff"):
            assert open_browser(portal).get(f"/test/{role}-only").status_code == 401


def test_changing_the_portal_header_gives_no_access(staff):
    answer = staff.get("/test/admin-only", headers={"X-Portal": "admin"})
    assert answer.status_code == 401


@pytest.mark.parametrize("portal", ["", "root", "ADMIN"])
def test_an_unknown_portal_is_refused(staff, portal):
    assert staff.get("/auth/me", headers={"X-Portal": portal}).status_code == 422


def test_a_temporary_password_must_be_changed_first(db, open_browser):
    save_user(db, temporary=True)
    browser = open_browser("staff")
    assert browser.login("staff@example.com").json()["session"]["must_change_password"] is True
    assert browser.is_logged_in()
    assert error_code(browser.get("/test/staff-only")) == "password_change_required"


@pytest.mark.parametrize("token", ["", "wrong"])
def test_a_change_needs_the_csrf_token(staff, token):
    answer = staff.post("/test/staff-only", headers={"X-CSRF-Token": token})
    assert (answer.status_code, error_code(answer)) == (403, "csrf_failed")
    assert staff.post("/test/staff-only").status_code == 200


def test_a_csrf_token_of_another_login_is_refused(staff, open_browser):
    other = open_browser("staff")
    other.login("staff@example.com")
    assert staff.post("/test/staff-only", headers={"X-CSRF-Token": other.csrf}).status_code == 403


@pytest.mark.parametrize("path", ["/auth/login", "/auth/refresh", "/auth/logout", "/test/staff-only"])
@pytest.mark.parametrize(
    "origin", ["https://evil.example", "null", ORIGINS["admin"], ORIGINS["staff"] + ".evil.example"]
)
def test_other_websites_cannot_send_requests(staff, path, origin):
    body = {"email": "staff@example.com", "password": "x"} if path == "/auth/login" else None
    answer = staff.post(path, body, headers={"Origin": origin})
    assert (answer.status_code, error_code(answer)) == (403, "wrong_origin")
    assert staff.is_logged_in()
