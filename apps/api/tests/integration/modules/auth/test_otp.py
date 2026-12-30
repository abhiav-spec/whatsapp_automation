from concurrent.futures import ThreadPoolExecutor

import pytest
from factories import error_code, otp_code, save_user

from modules.auth.utils.otp_util import code_for_step
from shared.constants.roles import Role


@pytest.fixture
def admin(db):
    return save_user(db, Role.ADMIN)


@pytest.fixture
def ready(admin, open_browser):
    """An admin who has set up OTP: the email, the secret and the recovery codes."""
    browser = open_browser("admin")
    browser.login(admin.email)
    secret, codes = browser.set_up_otp()
    return admin.email, secret, codes


def after_password(open_browser, email):
    browser = open_browser("admin")
    assert browser.login(email).json() == {"next": "enter_otp", "session": None}
    return browser


def verify(browser, code):
    return browser.post("/auth/otp/verify", {"code": code})


def test_a_password_alone_does_not_log_an_admin_in(admin, open_browser):
    browser = open_browser("admin")
    assert browser.login(admin.email).json() == {"next": "set_up_otp", "session": None}
    assert browser.cookie("access") is None
    assert browser.cookie("refresh") is None
    assert not browser.is_logged_in()


def test_first_login_sets_up_otp(db, admin, open_browser):
    browser = open_browser("admin")
    browser.login(admin.email)
    secret, codes = browser.set_up_otp()
    assert browser.is_logged_in()
    assert len(set(codes)) == 10
    assert secret.encode() not in bytes(db.one("select secret_encrypted from user_otp"))
    saved = [bytes(row[0]) for row in db.rows("select code_hash from recovery_codes")]
    assert len(saved) == 10
    assert not {code.encode() for code in codes} & set(saved)


def test_each_setup_try_gives_a_new_secret(admin, open_browser):
    browser = open_browser("admin")
    browser.login(admin.email)
    old = browser.post("/auth/otp/setup").json()["secret"]
    new = browser.post("/auth/otp/setup").json()["secret"]
    assert old != new
    assert browser.post("/auth/otp/confirm", {"code": otp_code(old)}).status_code == 401
    assert browser.post("/auth/otp/confirm", {"code": otp_code(new)}).status_code == 200


def test_a_finished_setup_cannot_be_replaced(ready, open_browser):
    # Otherwise a stolen password would be enough to connect another phone.
    email, secret, _ = ready
    browser = after_password(open_browser, email)
    assert error_code(browser.post("/auth/otp/setup")) == "otp_already_set_up"
    assert browser.post("/auth/otp/confirm", {"code": otp_code(secret, 1)}).status_code == 422
    assert verify(browser, otp_code(secret, 1)).status_code == 200


def test_the_next_login_needs_a_new_code(db, ready, open_browser):
    email, secret, _ = ready
    browser = after_password(open_browser, email)
    used = code_for_step(secret, db.one("select last_used_step from user_otp"))
    assert verify(browser, used).status_code == 401
    assert verify(browser, otp_code(secret, 1)).status_code == 200
    assert browser.is_logged_in()


def test_one_app_code_cannot_finish_two_logins(ready, open_browser):
    email, secret, _ = ready
    code = otp_code(secret, 1)
    assert verify(after_password(open_browser, email), code).status_code == 200
    assert verify(after_password(open_browser, email), code).status_code == 401


def test_a_finished_challenge_cannot_be_used_again(ready, open_browser):
    email, _, codes = ready
    browser = after_password(open_browser, email)
    challenge = browser.cookie("challenge")
    assert verify(browser, codes[0]).status_code == 200
    other = open_browser("admin")
    other.http.headers["Cookie"] = f"admin_challenge={challenge}"
    assert verify(other, codes[1]).status_code == 401


def test_the_code_must_come_within_five_minutes(db, ready, open_browser):
    email, _, codes = ready
    browser = after_password(open_browser, email)
    left = db.one(
        "select max(extract(epoch from expires_at - now())) from login_challenges where used_at is null"
    )
    assert 290 < left <= 300
    db.rows(
        "update login_challenges set created_at = now() - interval '6 minutes',"
        " expires_at = now() - interval '1 second'"
    )
    assert verify(browser, codes[0]).status_code == 401


def test_a_recovery_code_works_once(ready, open_browser):
    email, _, codes = ready
    assert verify(after_password(open_browser, email), codes[0].lower()).status_code == 200
    assert verify(after_password(open_browser, email), codes[0]).status_code == 401
    assert verify(after_password(open_browser, email), codes[1]).status_code == 200


def test_one_recovery_code_sent_four_times_at_once_logs_in_once(ready, open_browser):
    email, _, codes = ready
    browsers = [after_password(open_browser, email) for _ in range(4)]
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda b: verify(b, codes[0]).status_code, browsers))
    assert sorted(results) == [200, 401, 401, 401]


def test_wrong_codes_lock_the_account_and_warn_the_admins(db, ready, open_browser):
    email, _, codes = ready
    browser = after_password(open_browser, email)
    for _ in range(3):
        assert error_code(verify(browser, "wrong-code")) == "wrong_code"
    browser = after_password(open_browser, email)  # the password step must not clear the count
    for _ in range(2):
        verify(browser, "wrong-code")
    assert db.one("select locked_until > now() from users")
    assert verify(browser, codes[0]).status_code == 401
    assert db.one("select count(*) from alerts where alert_key like 'otp_locked%%'") == 1


@pytest.mark.parametrize("path", ["setup", "confirm", "verify"])
def test_otp_steps_need_the_password_first(open_browser, path):
    browser = open_browser("admin")
    body = None if path == "setup" else {"code": "123456"}
    assert browser.post(f"/auth/otp/{path}", body).status_code == 401
    browser.http.headers["Cookie"] = "admin_challenge=made-up"
    assert browser.post(f"/auth/otp/{path}", body).status_code == 401


def test_verify_needs_a_finished_setup(admin, open_browser):
    browser = open_browser("admin")
    browser.login(admin.email)
    assert error_code(verify(browser, "123456")) == "otp_setup_needed"
    browser.post("/auth/otp/setup")
    assert error_code(verify(browser, "123456")) == "otp_setup_needed"


@pytest.mark.parametrize("change", ["is_active = false", "role = 'staff'"])
def test_an_account_changed_during_login_is_refused(db, ready, open_browser, change):
    email, _, codes = ready
    browser = after_password(open_browser, email)
    db.rows(f"update users set {change}")  # noqa: S608 - fixed text from this file
    assert verify(browser, codes[0]).status_code == 401


@pytest.mark.parametrize("body", [{}, {"code": ""}, {"code": "12345"}, {"code": 123456}, {"code": "1" * 31}])
def test_a_badly_written_code_is_refused(open_browser, body):
    assert open_browser("admin").post("/auth/otp/verify", body).status_code == 422
    assert open_browser("admin").post("/auth/otp/confirm", body).status_code == 422


def test_otp_tries_are_limited(open_browser):
    browser = open_browser("admin")
    results = [verify(browser, "123456").status_code for _ in range(11)]
    assert results == [401] * 10 + [429]


def test_codes_and_secrets_never_reach_the_logs(db, admin, open_browser, caplog):
    caplog.set_level("DEBUG")
    browser = open_browser("admin")
    browser.login(admin.email)
    secret, codes = browser.set_up_otp()
    ours = "\n".join(r.getMessage() for r in caplog.records if not r.name.startswith(("httpx", "httpcore")))
    assert "/auth/otp/confirm" in ours
    saved = str(db.rows("select details from audit_logs"))
    for private in (secret, *codes):
        assert private not in ours
        assert private not in saved
