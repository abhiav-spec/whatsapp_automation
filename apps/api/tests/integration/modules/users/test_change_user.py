"""Rename, disable, enable, reset the password and reset OTP."""

from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest
from factories import PASSWORD, error_code, save_user, wait_for_locks


@pytest.fixture
def ravi(db):
    return save_user(db, email="ravi@example.com")


def actions(db):
    query = "select action from audit_logs where action like 'user.%%' order by id"
    return [row[0] for row in db.rows(query)]


def test_rename_keeps_the_user_logged_in(db, admin, ravi, open_browser):
    browser = open_browser("staff")
    browser.login(ravi.email)
    answer = admin.patch(f"/users/{ravi.id}", {"name": " Ravi K "})
    assert answer.json()["name"] == "Ravi K"
    assert browser.get("/auth/me").json()["user"]["name"] == "Ravi K"
    assert actions(db) == ["user.renamed"]


def test_disabling_ends_every_login_and_enabling_does_not_bring_them_back(db, admin, ravi, open_browser):
    browser = open_browser("staff")
    browser.login(ravi.email)
    assert admin.patch(f"/users/{ravi.id}", {"is_active": False}).json()["is_active"] is False
    assert not browser.is_logged_in()
    assert open_browser("staff").login(ravi.email).status_code == 401
    assert admin.patch(f"/users/{ravi.id}", {"is_active": True}).json()["is_active"] is True
    assert not browser.is_logged_in()
    assert browser.post("/auth/refresh").status_code == 401
    assert open_browser("staff").login(ravi.email).status_code == 200
    assert actions(db) == ["user.disabled", "user.enabled"]


def test_sending_the_same_values_records_nothing(db, admin, ravi, open_browser):
    browser = open_browser("staff")
    browser.login(ravi.email)
    assert admin.patch(f"/users/{ravi.id}", {"name": "Test User", "is_active": True}).status_code == 200
    assert browser.is_logged_in()
    assert actions(db) == []


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"name": None},
        {"name": " "},
        {"is_active": "maybe"},
        {"role": "admin"},
        {"email": "x@example.com"},
    ],
)
def test_wrong_changes_are_refused(admin, ravi, body):
    assert admin.patch(f"/users/{ravi.id}", body).status_code == 422


def test_admins_cannot_lock_themselves_out(db, admin):
    path = f"/users/{admin.user.id}"
    for answer in (
        admin.patch(path, {"is_active": False}),
        admin.post(path + "/reset-password"),
        admin.post(path + "/reset-otp"),
    ):
        assert (answer.status_code, error_code(answer)) == (422, "own_account")
    assert admin.is_logged_in()
    assert admin.patch(path, {"name": "Asha"}).status_code == 200


def test_two_admins_cannot_disable_each_other(db, database_url, admin, new_admin):
    other = new_admin("second@example.com")
    first_id = min(admin.user.id, other.user.id)
    with psycopg.connect(database_url) as holder, ThreadPoolExecutor(2) as pool:
        holder.execute("select 1 from users where id = %s for update", [first_id])
        a = pool.submit(admin.patch, f"/users/{other.user.id}", {"is_active": False})
        b = pool.submit(other.patch, f"/users/{admin.user.id}", {"is_active": False})
        wait_for_locks(db, 2)
        holder.rollback()
        assert sorted([a.result().status_code, b.result().status_code]) == [200, 401]
    assert db.one("select count(*) from users where role = 'admin' and is_active") == 1


def test_reset_password_gives_a_new_start(db, admin, ravi, open_browser):
    browser = open_browser("staff")
    browser.login(ravi.email)
    db.rows("update users set locked_until = now() + interval '9 minutes' where id = %s", ravi.id)
    answer = admin.post(f"/users/{ravi.id}/reset-password")
    assert answer.status_code == 200
    assert set(answer.json()) == {"temporary_password"}
    assert not browser.is_logged_in()
    assert open_browser("staff").login(ravi.email, PASSWORD).status_code == 401
    login = open_browser("staff").login(ravi.email, answer.json()["temporary_password"])
    assert login.json()["session"]["must_change_password"] is True
    assert actions(db) == ["user.password_reset"]
    assert answer.json()["temporary_password"] not in str(db.rows("select details from audit_logs"))


def test_each_reset_gives_another_password(admin, ravi, open_browser):
    path = f"/users/{ravi.id}/reset-password"
    first, second = (admin.post(path).json()["temporary_password"] for _ in range(2))
    assert open_browser("staff").login(ravi.email, first).status_code == 401
    assert open_browser("staff").login(ravi.email, second).status_code == 200


def test_reset_password_does_not_enable_a_disabled_account(db, admin, open_browser):
    user = save_user(db, email="old@example.com", active=False)
    password = admin.post(f"/users/{user.id}/reset-password").json()["temporary_password"]
    assert open_browser("staff").login(user.email, password).status_code == 401


def test_reset_password_keeps_an_admins_otp(admin, new_admin, open_browser):
    other = new_admin("second@example.com")
    password = admin.post(f"/users/{other.user.id}/reset-password").json()["temporary_password"]
    assert open_browser("admin").login(other.user.email, password).json()["next"] == "enter_otp"


def test_reset_otp_starts_the_setup_again(db, admin, new_admin, open_browser):
    other = new_admin("second@example.com")
    assert admin.post(f"/users/{other.user.id}/reset-otp").status_code == 204
    assert not other.is_logged_in()
    assert admin.is_logged_in()
    assert db.one("select count(*) from recovery_codes where user_id = %s", other.user.id) == 0
    assert open_browser("admin").login(other.user.email).json()["next"] == "set_up_otp"
    assert actions(db) == ["user.otp_reset"]


def test_staff_have_no_otp_to_reset(db, admin, ravi):
    assert error_code(admin.post(f"/users/{ravi.id}/reset-otp")) == "no_otp"
    assert actions(db) == []
