import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from factories import NEW_PASSWORD, PASSWORD, error_code, save_user

from modules.auth.services import complete_login_service
from modules.auth.utils import password_util
from shared.constants.roles import Role


def try_five_times(browser, email):
    for _ in range(5):
        assert browser.login(email, "wrong password").status_code == 401


def test_staff_can_log_in(db, open_browser):
    user = save_user(db)
    browser = open_browser("staff")
    answer = browser.login(user.email)
    assert answer.status_code == 200
    body = answer.json()
    assert body["next"] == "logged_in"
    assert body["session"]["user"] == {
        "id": str(user.id),
        "name": "Test User",
        "email": user.email,
        "role": "staff",
    }
    assert browser.is_logged_in()
    assert db.one("select count(*) from audit_logs where user_id = %s", user.id) == 1


def test_email_ignores_capitals_and_spaces(db, open_browser):
    save_user(db)
    assert open_browser("staff").login("  STAFF@Example.com ").status_code == 200


def test_the_answer_holds_no_password_or_token(db, open_browser):
    user = save_user(db)
    browser = open_browser("staff")
    text = browser.login(user.email).text
    saved_hash = db.one("select password_hash from users")
    for private in (PASSWORD, saved_hash, browser.cookie("access"), browser.cookie("refresh")):
        assert private and private not in text


def test_every_failure_gives_the_same_answer(db, open_browser):
    save_user(db)
    save_user(db, Role.ADMIN)
    save_user(db, email="disabled@example.com", active=False)
    save_user(db, email="locked@example.com")
    db.rows("update users set locked_until = now() + interval '5 minutes' where email like 'locked%%'")
    tries = [
        ("staff", "staff@example.com", "wrong password"),
        ("staff", "nobody@example.com", PASSWORD),
        ("staff", "disabled@example.com", PASSWORD),
        ("staff", "locked@example.com", PASSWORD),
        ("staff", "admin@example.com", PASSWORD),  # right password, wrong portal
        ("admin", "staff@example.com", PASSWORD),
    ]
    answers = set()
    for portal, email, password in tries:
        browser = open_browser(portal)
        answer = browser.login(email, password)
        error = answer.json()["error"]
        answers.add((answer.status_code, error["code"], error["message"]))
        assert not browser.http.cookies
    assert len(answers) == 1
    assert answers.pop()[0] == 401
    assert db.one("select count(*) from user_sessions") == 0


def test_an_unknown_email_takes_the_same_work(db, open_browser, monkeypatch):
    # Without the slow check, a quick answer would show that the email has no account.
    real, checks = password_util._hasher, []

    class Counting:
        hash = staticmethod(real.hash)

        def verify(self, saved_hash, password):
            checks.append(saved_hash)
            return real.verify(saved_hash, password)

    monkeypatch.setattr(password_util, "_hasher", Counting())
    open_browser("staff").login("nobody@example.com")
    assert len(checks) == 1


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"email": "staff@example.com"},
        {"password": PASSWORD},
        {"email": "", "password": ""},
        {"email": "staff@example.com", "password": ""},
        {"email": "not-an-email", "password": PASSWORD},
        {"email": "a@b@c.com", "password": PASSWORD},
        {"email": "staff@example.com", "password": "x" * 129},
        {"email": "x" * 250 + "@a.in", "password": PASSWORD},
        {"email": ["staff@example.com"], "password": PASSWORD},
        {"email": {"$ne": None}, "password": {"$ne": None}},
        {"email": "staff@example.com", "password": PASSWORD, "role": "admin"},
        {"email": "sta\x00ff@example.com", "password": PASSWORD},
        [],
    ],
)
def test_wrong_input_is_refused_without_repeating_it(db, open_browser, body):
    save_user(db)
    answer = open_browser("staff").post("/auth/login", body)
    assert answer.status_code == 422
    assert error_code(answer) == "wrong_input"
    assert PASSWORD not in answer.text
    assert "x" * 100 not in answer.text


@pytest.mark.parametrize("text", ["' OR '1'='1", "'; drop table users; --", "x\x00y", "\\ud800", "🙂" * 20])
def test_strange_passwords_are_only_wrong_passwords(db, open_browser, text):
    save_user(db)
    assert open_browser("staff").login("staff@example.com", text).status_code == 401
    assert db.one("select count(*) from users") == 1


def test_sql_in_the_email_is_only_text(db, open_browser):
    save_user(db)
    assert open_browser("staff").login("'or'1'='1'--@example.com").status_code == 401


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"{",
        b"null",
        b'{"email": "staff@example.com", "password": "\\ud800"}',
        b'{"email": "\\ud800@example.com", "password": "x"}',
    ],
)
def test_broken_json_is_refused(db, open_browser, raw):
    browser = open_browser("staff")
    answer = browser.http.post("/auth/login", content=raw, headers={"Content-Type": "application/json"})
    assert answer.status_code == 422


def test_five_wrong_tries_lock_the_account(db, open_browser):
    user = save_user(db)
    browser = open_browser("staff")
    try_five_times(browser, user.email)
    assert browser.login(user.email).status_code == 401
    minutes = db.one("select extract(epoch from locked_until - now()) / 60 from users")
    assert 14 < minutes <= 15
    assert db.one("select count(*) from audit_logs where record_id = %s", str(user.id)) == 1


def test_wrong_tries_at_the_same_moment_are_all_counted(db, open_browser):
    user = save_user(db)
    browsers = [open_browser("staff") for _ in range(5)]
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda b: b.login(user.email, "wrong password"), browsers))
    assert db.one("select locked_until is not null from users")


def test_the_lock_ends_after_its_time(db, open_browser):
    user = save_user(db)
    browser = open_browser("staff")
    try_five_times(browser, user.email)
    db.rows("update users set locked_until = now() - interval '1 second'")
    assert browser.login(user.email).status_code == 200


def test_a_correct_login_clears_the_count(db, open_browser):
    user = save_user(db)
    browser = open_browser("staff")
    for _ in range(4):
        browser.login(user.email, "wrong password")
    assert browser.login(user.email).status_code == 200
    assert db.one("select failed_login_count from users") == 0


def test_one_address_gets_ten_tries_a_minute(db, open_browser):
    browser = open_browser("staff")
    results = [browser.login(f"user{i}@example.com").status_code for i in range(11)]
    assert results == [401] * 10 + [429]


def test_nothing_is_saved_when_the_login_breaks_halfway(db, open_browser, monkeypatch):
    user = save_user(db)

    def broken(*args, **kwargs):
        raise RuntimeError("made-up fault")

    monkeypatch.setattr(complete_login_service, "write_audit_log", broken)
    browser = open_browser("staff")
    answer = browser.login(user.email)
    assert (answer.status_code, error_code(answer)) == (500, "server_error")
    assert "made-up fault" not in answer.text
    assert db.one("select count(*) from user_sessions") == 0
    assert db.one("select last_login_at from users") is None


def test_passwords_and_tokens_never_reach_the_logs(db, open_browser, caplog):
    caplog.set_level("DEBUG")
    user = save_user(db)
    browser = open_browser("staff")
    browser.login(user.email, "wrong password 1")
    browser.login(user.email)
    old = [browser.cookie("access"), browser.cookie("refresh")]
    browser.post("/auth/refresh")
    browser.post("/auth/change-password", {"current_password": PASSWORD, "new_password": NEW_PASSWORD})
    ours = "\n".join(r.getMessage() for r in caplog.records if not r.name.startswith(("httpx", "httpcore")))
    assert "/auth/login" in ours  # the logs were really read
    saved = json.dumps(db.rows("select details from audit_logs"), default=str)
    for private in ("wrong password 1", PASSWORD, NEW_PASSWORD, browser.cookie("refresh"), *old):
        assert private not in ours
        assert private not in saved
