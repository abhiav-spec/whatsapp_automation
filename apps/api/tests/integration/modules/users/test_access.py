"""Who may use the users APIs."""

from uuid import uuid4

import pytest
from factories import error_code, save_user

APIS = [
    ("POST", "/users"),
    ("GET", "/users"),
    ("PATCH", "/users/{id}"),
    ("POST", "/users/{id}/reset-password"),
    ("POST", "/users/{id}/reset-otp"),
    ("GET", "/users/{id}/activity"),
]


@pytest.mark.parametrize(("method", "path"), APIS)
def test_only_admins_get_in(db, open_browser, method, path):
    path = path.replace("{id}", str(uuid4()))
    assert open_browser("admin").http.request(method, path).status_code == 401
    save_user(db)
    staff = open_browser("staff")
    staff.login("staff@example.com")
    answer = staff.http.request(method, path, headers={"X-CSRF-Token": staff.csrf})
    # 403 comes before any answer about the input or the account.
    assert (answer.status_code, error_code(answer)) == (403, "not_allowed")


def test_the_list_above_is_complete(app):
    found = {
        (method.upper(), path.replace("/api/v1", "").replace("{user_id}", "{id}"))
        for path, methods in app.openapi()["paths"].items()
        for method in methods
        if path.startswith("/api/v1/users")
    }
    assert found == set(APIS)


@pytest.mark.parametrize(("method", "path"), [api for api in APIS if api[0] != "GET"])
def test_changes_need_the_csrf_token(admin, method, path):
    answer = admin.http.request(method, path.replace("{id}", str(uuid4())))
    assert (answer.status_code, error_code(answer)) == (403, "csrf_failed")


def test_an_unknown_account_is_not_found(admin):
    path = f"/users/{uuid4()}"
    assert admin.patch(path, {"name": "Ravi"}).status_code == 404
    assert admin.post(path + "/reset-password").status_code == 404
    assert admin.post(path + "/reset-otp").status_code == 404
    assert admin.get(path + "/activity").status_code == 404
    assert admin.get("/users/not-an-id/activity").status_code == 422
