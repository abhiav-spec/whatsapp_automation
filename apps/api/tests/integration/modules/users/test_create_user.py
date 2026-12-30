from concurrent.futures import ThreadPoolExecutor

import pytest
from factories import NEW_PASSWORD, error_code, save_user

RAVI = {"name": "Ravi", "email": "ravi@example.com"}


def test_an_admin_creates_a_staff_member_who_logs_in(db, admin, open_browser):
    answer = admin.post("/users", {"name": "  Ravi ", "email": " Ravi@Example.com "})
    assert answer.status_code == 201
    body = answer.json()
    assert body["user"]["name"] == "Ravi"
    assert body["user"]["email"] == "ravi@example.com"
    assert body["user"]["role"] == "staff"
    assert body["user"]["is_active"] is True

    password = body["temporary_password"]
    ravi = open_browser("staff")
    assert ravi.login("ravi@example.com", password).json()["session"]["must_change_password"] is True
    assert error_code(ravi.get("/test/staff-only")) == "password_change_required"
    change = {"current_password": password, "new_password": NEW_PASSWORD}
    assert ravi.post("/auth/change-password", change).status_code == 204
    assert ravi.get("/test/staff-only").status_code == 200


def test_the_password_is_saved_only_as_a_hash_and_never_logged(db, admin, caplog):
    caplog.set_level("DEBUG")
    answer = admin.post("/users", RAVI)
    password = answer.json()["temporary_password"]
    saved_hash = db.one("select password_hash from users where email = 'ravi@example.com'")
    assert saved_hash.startswith("$argon2id$")
    assert saved_hash not in answer.text
    assert answer.headers["cache-control"] == "no-store"
    ours = "\n".join(r.getMessage() for r in caplog.records if not r.name.startswith(("httpx", "httpcore")))
    assert "/api/v1/users" in ours
    assert password not in ours
    assert password not in str(db.rows("select details from audit_logs"))


def test_who_created_the_account_is_recorded(db, admin):
    user = admin.post("/users", RAVI).json()["user"]
    assert db.one("select created_by from users where id = %s", user["id"]) == admin.user.id
    rows = db.rows("select user_id, record_id from audit_logs where action = 'user.created'")
    assert rows == [(admin.user.id, user["id"])]


def test_an_email_is_used_once(db, admin):
    save_user(db, email="ravi@example.com", active=False)
    answer = admin.post("/users", {"name": "Ravi", "email": "RAVI@example.com"})
    assert (answer.status_code, error_code(answer)) == (422, "email_in_use")
    assert db.one("select count(*) from users where email = 'ravi@example.com'") == 1
    assert db.one("select count(*) from audit_logs where action = 'user.created'") == 0


def test_one_email_sent_four_times_at_once_makes_one_account(db, admin):
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda _: admin.post("/users", RAVI).status_code, range(4)))
    assert sorted(results) == [201, 422, 422, 422]


@pytest.mark.parametrize(
    "change",
    [
        {"name": ""},
        {"name": "   "},
        {"name": "x" * 101},
        {"name": "Ra\x00vi"},
        {"name": None},
        {"email": "ravi"},
        {"email": "ra\x00vi@example.com"},
        {"role": "admin"},
        {"role": "owner"},
        {"password": "my own password"},
        {"is_active": False},
        {"must_change_password": False},
    ],
)
def test_wrong_input_creates_nothing(db, admin, change):
    assert admin.post("/users", {**RAVI, **change}).status_code == 422
    assert db.one("select count(*) from users") == 1
