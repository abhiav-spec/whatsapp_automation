"""The hourly check, the settings page, the emergency stop and starting again."""

import asyncio
import json
import logging
from contextlib import asynccontextmanager
from datetime import timedelta

import pytest
from factories import error_code, wait_for_locks
from fake_meta.server import PHONE_NUMBER_ID, TOKEN
from sqlalchemy.exc import OperationalError

from core import cli
from modules.whatsapp_account.jobs.refresh_account_job import refresh_account_job
from modules.whatsapp_account.repositories.lock_account_repository import lock_account
from modules.whatsapp_account.services.emergency_pause_service import pause_all_sending
from shared.database.engine import create_engine
from shared.database.session import create_session_factory
from shared.whatsapp.client import create_whatsapp_client
from shared.whatsapp.error_codes import PauseReason
from workers import dispatcher

PATH = "/settings/whatsapp"
RESUME = PATH + "/resume"


@pytest.fixture
def settings(app, db, meta):
    return app.state.settings


@asynccontextmanager
async def sessions(settings):
    engine = create_engine(settings.sqlalchemy_url)
    try:
        yield create_session_factory(engine)
    finally:
        await engine.dispose()


@pytest.fixture
def check(settings):
    """Run the hourly job once, as the dispatcher does."""

    async def run() -> timedelta:
        whatsapp = create_whatsapp_client(settings)
        try:
            async with sessions(settings) as factory:
                return await refresh_account_job(factory, whatsapp)
        finally:
            await whatsapp.close()

    return lambda: asyncio.run(run())


@pytest.fixture
def pause(settings):
    async def run(reason: PauseReason) -> None:
        async with sessions(settings) as factory, factory() as session, session.begin():
            await pause_all_sending(session, PHONE_NUMBER_ID, reason)

    return lambda reason: asyncio.run(run(reason))


def test_the_check_saves_what_meta_says(admin, check, meta):
    before = admin.get(PATH)
    assert (before.status_code, before.json()["connection"]) == (200, "not_checked")
    assert before.json()["daily_limit"] is None
    assert check() == timedelta(hours=1)
    status = admin.get(PATH).json()
    assert status.pop("checked_at")
    assert status == {
        "connection": "working",
        "missing_settings": [],
        "check_error": None,
        "display_phone": "+1 555-000-0001",
        "number_status": "CONNECTED",
        "quality_rating": "GREEN",
        "daily_limit": 250,
        "is_unlimited": False,
        "sending_paused": False,
        "pause_reason": None,
        "paused_at": None,
    }


def test_the_page_never_waits_for_meta(admin, check, meta):
    check()
    meta.requests.clear()
    assert admin.get(PATH).json()["connection"] == "working"
    assert meta.requests == []


def test_the_limit_follows_meta(admin, check, meta):
    def limit(tier):
        meta.answer(whatsapp_business_manager_messaging_limit=tier)
        check()
        status = admin.get(PATH).json()
        return status["daily_limit"], status["is_unlimited"]

    assert limit("TIER_2K") == (2000, False)
    assert limit("TIER_NOT_SET") == (2000, False)  # nothing usable, so the saved limit stays
    assert limit("TIER_UNLIMITED") == (None, True)
    assert limit("TIER_NEW") == (None, True)
    assert limit("TIER_250") == (250, False)


def test_a_new_number_without_a_limit_starts_at_250(admin, check, meta):
    meta.answer(whatsapp_business_manager_messaging_limit="TIER_NOT_SET")
    check()
    assert admin.get(PATH).json()["daily_limit"] == 250


def test_the_last_values_stay_when_meta_does_not_answer(admin, db, check, meta):
    check()
    meta.answer_raw("Down", 503)
    assert check() == timedelta(minutes=5)
    status = admin.get(PATH).json()
    assert (status["connection"], status["check_error"]) == ("failing", "no_answer")
    assert (status["daily_limit"], status["quality_rating"]) == (250, "GREEN")
    assert status["checked_at"]
    assert status["sending_paused"] is False
    assert db.one("select count(*) from alerts") == 0
    meta.answer()
    check()
    assert admin.get(PATH).json()["connection"] == "working"


def test_an_error_about_permission_does_not_stop_sending(admin, check, meta):
    meta.fail(10, 403)
    check()
    status = admin.get(PATH).json()
    assert (status["check_error"], status["sending_paused"]) == ("refused", False)


def test_an_old_check_is_shown_as_old(admin, db, check):
    check()
    db.rows("update whatsapp_account set checked_at = now() - interval '119 minutes'")
    assert admin.get(PATH).json()["connection"] == "working"
    db.rows("update whatsapp_account set checked_at = now() - interval '121 minutes'")
    assert admin.get(PATH).json()["connection"] == "old"


def test_an_expired_token_stops_all_sending_once(admin, db, check, meta):
    check()
    meta.fail(190, 401)
    check()
    first = admin.get(PATH).json()
    assert (first["sending_paused"], first["pause_reason"]) == (True, "token_expired")
    assert (first["connection"], first["check_error"]) == ("failing", "token_expired")
    check()
    assert admin.get(PATH).json()["paused_at"] == first["paused_at"]
    alerts = db.rows("select alert_key, message, resolved_at from alerts")
    assert alerts == [
        ("token_expired", "All sending stopped: the WhatsApp access token no longer works.", None)
    ]
    logs = db.rows("select user_id, record_type, details from audit_logs where action = %s", PAUSED)
    assert logs == [(None, "whatsapp_account", {"reason": "token_expired"})]


PAUSED, RESUMED = "whatsapp.sending_paused", "whatsapp.sending_resumed"


def test_a_check_that_works_does_not_start_sending_again(admin, check, pause):
    pause(PauseReason.PAYMENT_PROBLEM)
    check()
    status = admin.get(PATH).json()
    assert (status["connection"], status["pause_reason"]) == ("working", "payment_problem")


def test_a_new_reason_replaces_the_old_one(admin, db, pause):
    pause(PauseReason.PAYMENT_PROBLEM)
    first = admin.get(PATH).json()["paused_at"]
    pause(PauseReason.ACCOUNT_RESTRICTED)
    status = admin.get(PATH).json()
    assert status["pause_reason"] == "account_restricted"
    assert status["paused_at"] > first
    assert db.one("select count(*) from alerts") == 2


def test_an_admin_starts_sending_again(admin, db, check, meta):
    meta.fail(190, 401)
    check()
    db.rows("insert into alerts (alert_key, message) values ('other', 'Another problem')")
    meta.answer(whatsapp_business_manager_messaging_limit="TIER_2K")
    answer = admin.post(RESUME)
    assert answer.status_code == 200
    status = answer.json()
    assert (status["sending_paused"], status["pause_reason"], status["paused_at"]) == (False, None, None)
    assert (status["connection"], status["daily_limit"]) == ("working", 2000)
    saved = admin.get(PATH).json()
    assert {**saved, "checked_at": None} == {**status, "checked_at": None}
    alerts = dict(db.rows("select alert_key, resolved_by from alerts"))
    assert alerts == {"token_expired": admin.user.id, "other": None}
    assert db.one("select count(*) from alerts where resolved_at is not null") == 1
    row = db.rows("select user_id, host(ip_address), details from audit_logs where action = %s", RESUMED)
    assert row == [(admin.user.id, "127.0.0.1", {"reason": "token_expired"})]


def test_sending_stays_stopped_while_meta_refuses(admin, db, pause, meta):
    pause(PauseReason.ACCOUNT_RESTRICTED)
    meta.fail(368, 403)
    answer = admin.post(RESUME)
    assert (answer.status_code, error_code(answer)) == (422, "still_blocked")
    assert TOKEN not in answer.text and "Secret text" not in answer.text
    meta.answer_raw("Down", 503)
    answer = admin.post(RESUME)
    assert (answer.status_code, error_code(answer)) == (503, "whatsapp_no_answer")
    status = admin.get(PATH).json()
    assert (status["sending_paused"], status["check_error"]) == (True, "no_answer")
    assert db.one("select count(*) from audit_logs where action = %s", RESUMED) == 0


def test_starting_again_when_nothing_is_stopped(admin, db, check, meta):
    assert admin.post(RESUME).json()["connection"] == "not_checked"
    check()
    meta.requests.clear()
    answer = admin.post(RESUME)
    assert (answer.status_code, answer.json()["sending_paused"]) == (200, False)
    assert meta.requests == []
    assert db.one("select count(*) from audit_logs where action = %s", RESUMED) == 0


def test_a_new_problem_during_the_check_wins(admin, db, pause, meta):
    pause(PauseReason.PAYMENT_PROBLEM)

    def new_problem():
        meta.while_answering = None
        pause(PauseReason.NUMBER_RESTRICTED)

    meta.while_answering = new_problem
    answer = admin.post(RESUME)
    assert (answer.status_code, error_code(answer)) == (422, "paused_again")
    assert admin.get(PATH).json()["pause_reason"] == "number_restricted"
    assert db.one("select count(*) from alerts where resolved_at is null") == 2


def test_the_database_is_not_held_while_meta_answers(admin, db, pause, meta):
    pause(PauseReason.PAYMENT_PROBLEM)
    waiting = []
    query = (
        "select count(*) from pg_stat_activity"
        " where datname = current_database() and state = 'idle in transaction'"
    )
    meta.while_answering = lambda: waiting.append(db.one(query))
    assert admin.post(RESUME).status_code == 200
    assert waiting == [0]


@pytest.mark.parametrize("known", [False, True])
def test_the_same_problem_from_many_senders_is_saved_once(settings, db, known):
    if known:
        db.rows("insert into whatsapp_account (phone_number_id) values (%s)", PHONE_NUMBER_ID)

    async def run():
        async with sessions(settings) as factory:

            async def stop():
                async with factory() as session, session.begin():
                    await pause_all_sending(session, PHONE_NUMBER_ID, PauseReason.TOKEN_EXPIRED)

            async with factory() as holder, holder.begin():
                await lock_account(holder, PHONE_NUMBER_ID)
                others = [asyncio.create_task(stop()) for _ in range(3)]
                await asyncio.to_thread(wait_for_locks, db, 3)
                await pause_all_sending(holder, PHONE_NUMBER_ID, PauseReason.TOKEN_EXPIRED)
            await asyncio.gather(*others)

    asyncio.run(run())
    assert db.one("select count(*) from audit_logs where action = %s", PAUSED) == 1


@pytest.mark.parametrize(("method", "path"), [("GET", PATH), ("POST", RESUME)])
def test_only_admins_get_in(db, open_browser, staff, pause, method, path):
    pause(PauseReason.PAYMENT_PROBLEM)
    assert open_browser("admin").http.request(method, path).status_code == 401
    answer = staff.http.request(method, path, headers={"X-CSRF-Token": staff.csrf})
    assert (answer.status_code, error_code(answer)) == (403, "not_allowed")
    assert db.one("select sending_paused from whatsapp_account")


def test_starting_again_has_a_limit(admin):
    assert [admin.post(RESUME).status_code for _ in range(10)] == [200] * 10
    assert error_code(admin.post(RESUME)) == "too_many_requests"


def test_starting_again_needs_the_csrf_token(admin):
    admin.csrf = ""
    assert error_code(admin.post(RESUME)) == "csrf_failed"


def test_without_settings_the_page_names_what_is_missing(app, admin, monkeypatch):
    values = {"whatsapp_access_token": None, "graph_api_version": None}
    changed = app.state.settings.model_copy(update=values)
    monkeypatch.setitem(app.state._state, "settings", changed)
    monkeypatch.setitem(app.state._state, "whatsapp", None)
    status = admin.get(PATH).json()
    assert status["connection"] == "not_set_up"
    assert status["missing_settings"] == ["WHATSAPP_ACCESS_TOKEN", "GRAPH_API_VERSION"]
    assert error_code(admin.post(RESUME)) == "whatsapp_not_set_up"


def test_the_token_and_meta_text_are_never_shown_or_saved(admin, db, check, meta, caplog):
    caplog.set_level(logging.DEBUG)
    meta.fail(190, 401)
    check()
    saved = db.rows("select to_jsonb(a) from whatsapp_account a union all select to_jsonb(b) from alerts b")
    seen = json.dumps(saved) + admin.get(PATH).text + caplog.text
    assert "Meta error 190" in caplog.text
    assert TOKEN not in seen and "Secret text" not in seen


def test_the_job_survives_a_database_fault(check, db, caplog):
    db.rows("alter table whatsapp_account rename to away")
    try:
        assert check() == timedelta(minutes=5)
    finally:
        db.rows("alter table away rename to whatsapp_account")
    assert "could not be saved" in caplog.text


def test_the_dispatcher_repeats_the_check_until_it_is_stopped(settings, meta, monkeypatch, new_settings):
    async def quick(*args):
        await refresh_account_job(*args)
        return timedelta(milliseconds=10)

    async def never(*_):
        return timedelta(days=1)

    monkeypatch.setattr(dispatcher, "JOBS", (never, quick))  # a long wait must not hold up the other

    async def run():
        stop = asyncio.Event()
        task = asyncio.create_task(dispatcher.run(settings, stop))
        async with asyncio.timeout(10):
            while len(meta.requests) < 3:  # noqa: ASYNC110 - the other side is a thread
                await asyncio.sleep(0.01)
            stop.set()
            return await task

    assert asyncio.run(run()) == 0
    assert asyncio.run(dispatcher.run(new_settings(), asyncio.Event())) == 1


@pytest.fixture
def command(settings, monkeypatch, capsys):
    monkeypatch.setattr(cli, "get_settings", lambda: settings)
    monkeypatch.setattr(cli, "get_database_settings", lambda: settings)
    monkeypatch.setattr("sys.argv", ["cli", "check-whatsapp"])

    def run():
        code = cli.main()
        shown = capsys.readouterr()
        assert TOKEN not in shown.out + shown.err
        return code, shown.out + shown.err

    return run


def test_the_command_checks_whatsapp(command, meta, db):
    code, text = command()
    assert code == 0
    assert "WhatsApp connected" in text and "+1 555-000-0001" in text and "250" in text
    assert db.one("select checked_at is not null from whatsapp_account")
    meta.answer_raw("Down", 503)
    assert command() == (1, "Meta did not answer. Check your internet connection and try again.\n")
    meta.fail(190, 401)
    code, text = command()
    assert code == 1 and "token no longer works" in text
    meta.answer()
    assert "Sending is paused: token_expired" in command()[1]


def test_the_command_names_missing_settings(command, monkeypatch, new_settings):
    monkeypatch.setattr(cli, "get_settings", new_settings)
    code, text = command()
    assert code == 1 and "WHATSAPP_ACCESS_TOKEN" in text


def test_the_command_explains_an_old_database(command, db):
    db.rows("alter table whatsapp_account rename column check_error to away")
    try:
        code, text = command()
    finally:
        db.rows("alter table whatsapp_account rename column away to check_error")
    assert code == 1 and "alembic upgrade head" in text


def test_a_job_with_a_database_fault_runs_again(monkeypatch, caplog):
    monkeypatch.setattr(dispatcher, "AFTER_A_FAULT", timedelta(0))
    stop = asyncio.Event()
    runs = []

    async def job():
        runs.append(1)
        if len(runs) == 3:
            stop.set()
        raise OperationalError("secret query", {}, Exception("secret"))

    asyncio.run(dispatcher.repeat(job, stop))
    assert len(runs) == 3
    assert "job failed: OperationalError" in caplog.text and "secret" not in caplog.text
