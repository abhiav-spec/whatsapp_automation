"""Who may use the contacts, imports, consent and tags APIs."""

from uuid import uuid4

import pytest
from factories import error_code

FOR_ALL = [
    ("POST", "/contacts"),
    ("GET", "/contacts"),
    ("GET", "/contacts/{id}"),
    ("PATCH", "/contacts/{id}"),
    ("POST", "/contacts/{id}/consent"),
    ("POST", "/contacts/{id}/opt-out"),
    ("POST", "/contacts/import"),
    ("GET", "/imports/{id}"),
    ("GET", "/imports/{id}/rejections"),
    ("POST", "/tags"),
    ("GET", "/tags"),
]
FOR_ADMINS = [
    ("GET", "/contacts/export"),
    ("DELETE", "/contacts/{id}"),
    ("POST", "/contacts/{id}/reverse-opt-out"),
]


@pytest.mark.parametrize(("method", "path"), FOR_ALL + FOR_ADMINS)
def test_nobody_gets_in_without_a_login(open_browser, method, path):
    for portal in ("admin", "staff"):
        answer = open_browser(portal).http.request(method, path.replace("{id}", str(uuid4())))
        assert answer.status_code == 401


@pytest.mark.parametrize(("method", "path"), FOR_ADMINS)
def test_staff_cannot_use_the_admin_apis(db, staff, add_contact, method, path):
    contact = add_contact()
    path = path.replace("{id}", contact["id"])
    answer = staff.http.request(method, path, headers={"X-CSRF-Token": staff.csrf})
    assert (answer.status_code, error_code(answer)) == (403, "not_allowed")
    assert db.one("select erased_at from contacts") is None


def test_admins_can_do_everything_staff_can(admin):
    contact = admin.post("/contacts", {"phone": "9876543210"}).json()
    assert admin.get(f"/contacts/{contact['id']}").status_code == 200
    assert admin.patch(f"/contacts/{contact['id']}", {"name": "Asha"}).status_code == 200
    assert admin.post("/tags", {"name": "VIP"}).status_code == 201
    assert admin.get("/tags").status_code == 200


@pytest.mark.parametrize(
    "path",
    [
        "/contacts",
        "/contacts/import",
        "/tags",
        f"/contacts/{uuid4()}/consent",
        f"/contacts/{uuid4()}/opt-out",
    ],
)
def test_changes_need_the_csrf_token(staff, path):
    staff.csrf = ""
    assert error_code(staff.post(path, {})) == "csrf_failed"


def test_the_lists_above_are_complete(app):
    found = {
        (
            method.upper(),
            path.replace("/api/v1", "").replace("{contact_id}", "{id}").replace("{import_id}", "{id}"),
        )
        for path, methods in app.openapi()["paths"].items()
        for method in methods
        if path.startswith(("/api/v1/contacts", "/api/v1/imports", "/api/v1/tags"))
    }
    assert found == set(FOR_ALL + FOR_ADMINS)


def test_an_unknown_customer_is_not_found(admin):
    path = f"/contacts/{uuid4()}"
    assert admin.get(path).status_code == 404
    assert admin.patch(path, {"name": "Asha"}).status_code == 404
    details = {"source": "website", "proof_note": "x"}
    for action in ("consent", "opt-out", "reverse-opt-out"):
        assert admin.post(f"{path}/{action}", details).status_code == 404
    answer = admin.http.delete(path, headers={"X-CSRF-Token": admin.csrf})
    assert answer.status_code == 404
