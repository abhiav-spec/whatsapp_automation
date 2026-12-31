"""Copying templates from Meta, and the list for staff."""

import asyncio
from datetime import timedelta

import pytest
from factories import error_code, wait_for_locks
from fake_meta.server import TOKEN, template

from modules.templates.jobs.sync_templates_job import sync_templates_job
from modules.templates.repositories.sync_templates_repository import SYNC_LOCK
from shared.database.engine import create_engine
from shared.database.session import create_session_factory
from shared.whatsapp.client import create_whatsapp_client

SYNC = "/templates/sync"
IMAGE = {"type": "HEADER", "format": "IMAGE"}


def names(browser, **filters):
    answer = browser.get("/templates", params=filters)
    assert answer.status_code == 200, answer.text
    return [item["name"] for item in answer.json()["items"]]


@pytest.fixture
def sync(admin, meta):
    def run(*templates) -> dict:
        meta.pages = [list(templates)]
        answer = admin.post(SYNC)
        assert answer.status_code == 200, answer.text
        return answer.json()

    return run


@pytest.fixture
def daily_job(app, db, meta):
    async def run() -> timedelta:
        settings = app.state.settings
        engine, whatsapp = create_engine(settings.sqlalchemy_url), create_whatsapp_client(settings)
        try:
            return await sync_templates_job(create_session_factory(engine), whatsapp)
        finally:
            await whatsapp.close()
            await engine.dispose()

    return lambda: asyncio.run(run())


def test_staff_see_what_the_admin_loaded(sync, staff):
    header = {"type": "HEADER", "format": "TEXT", "text": "Sale"}
    footer = {"type": "FOOTER", "text": "Reply STOP to opt out"}
    button = {"type": "BUTTONS", "buttons": [{"type": "QUICK_REPLY", "text": "Tell me more"}]}
    result = sync(template("offer", "Hi {{1}}, get {{2}} off.", header, footer, button))
    assert result == {"total": 1, "approved": 1, "added": 1, "changed": 0, "removed": 0}
    page = staff.get("/templates").json()
    assert (page["total"], page["page"], page["page_size"]) == (1, 1, 25)
    [item] = page["items"]
    assert item.pop("id") and item.pop("synced_at")
    assert item == {
        "name": "offer",
        "language": "en",
        "category": "MARKETING",
        "status": "APPROVED",
        "header": "Sale",
        "body": "Hi {{1}}, get {{2}} off.",
        "footer": "Reply STOP to opt out",
        "buttons": ["Tell me more"],
        "variables": ["1", "2"],
        "can_use": True,
        "problem": None,
    }


def test_only_approved_templates_are_shown_at_first(sync, staff):
    sync(template("good"), template("waiting", status="PENDING"), template("bad", status="REJECTED"))
    assert names(staff) == ["good"]
    assert names(staff, include_unapproved=True) == ["bad", "good", "waiting"]
    items = staff.get("/templates", params={"include_unapproved": True}).json()["items"]
    assert [(item["can_use"], item["problem"]) for item in items] == [
        (False, "not_approved"),
        (True, None),
        (False, "not_approved"),
    ]


def test_a_template_with_a_picture_is_shown_but_cannot_be_used(sync, staff):
    sync(template("picture", "Hi", IMAGE))
    [item] = staff.get("/templates").json()["items"]
    assert (item["can_use"], item["problem"]) == (False, "header_needs_file")


def test_a_second_sync_changes_the_same_rows(sync, staff, db):
    sync(template("offer"), template("news"))
    before = dict(db.rows("select name, id from templates"))
    assert sync(template("offer"), template("news"))["changed"] == 0
    result = sync(template("offer", "Hello {{1}}"), template("news", status="PAUSED"))
    assert result == {"total": 2, "approved": 1, "added": 0, "changed": 2, "removed": 0}
    assert dict(db.rows("select name, id from templates")) == before
    assert [item["body"] for item in staff.get("/templates").json()["items"]] == ["Hello {{1}}"]


def test_a_template_deleted_at_meta_stays_only_for_old_campaigns(sync, staff, db):
    sync(template("offer"), template("news"))
    first_id = db.one("select id from templates where name = 'offer'")
    assert sync(template("news"))["removed"] == 1
    assert sync(template("news"))["removed"] == 0
    assert names(staff, include_unapproved=True) == ["news"]
    assert db.one("select status from templates where name = 'offer'") == "DELETED"
    # The same name again, but a new template at Meta
    assert sync(template("news"), template("offer", id="new-id"))["changed"] == 1
    assert names(staff) == ["news", "offer"]
    assert db.rows("select id, meta_template_id from templates where name = 'offer'") == [
        (first_id, "new-id")
    ]


def test_the_same_name_in_two_languages(sync, staff):
    sync(template("offer"), template("offer", "नमस्ते", id="hindi", language="hi"))
    items = staff.get("/templates").json()["items"]
    assert [(item["language"], item["body"]) for item in items] == [
        ("en", "Hi {{1}}, get {{2}} off."),
        ("hi", "नमस्ते"),
    ]


@pytest.mark.parametrize("old_first", [True, False])
def test_the_approved_one_wins_while_meta_deletes_the_other(sync, staff, old_first):
    both = [template("offer", "Old", id="old", status="PENDING_DELETION"), template("offer", "New", id="new")]
    result = sync(*(both if old_first else reversed(both)))
    assert (result["total"], result["added"]) == (1, 1)
    assert [item["body"] for item in staff.get("/templates").json()["items"]] == ["New"]


def test_search_and_pages(sync, staff):
    sync(template("diwali_offer", "50% off"), template("news", "Diwali hours"), template("other", "Hello"))
    assert names(staff, search="DIWALI") == ["diwali_offer", "news"]
    assert names(staff, search="0%") == ["diwali_offer"]
    assert names(staff, search="%") == ["diwali_offer"]
    assert names(staff, page=2, page_size=2) == ["other"]
    assert staff.get("/templates", params={"page_size": 2}).json()["total"] == 3
    assert staff.get("/templates", params={"unknown": 1}).status_code == 422


def test_nothing_changes_when_meta_fails(sync, admin, staff, meta, db):
    sync(template("offer"))
    meta.answer_raw("Down", 503)
    answer = admin.post(SYNC)
    assert (answer.status_code, error_code(answer)) == (503, "whatsapp_no_answer")
    meta.fail(190, 401)
    answer = admin.post(SYNC)
    assert (answer.status_code, error_code(answer)) == (422, "whatsapp_refused")
    assert TOKEN not in answer.text and "Secret text" not in answer.text
    assert names(staff) == ["offer"]
    assert db.one("select count(*) from audit_logs where action = 'template.synced'") == 1


def test_half_a_list_removes_nothing(sync, admin, staff, meta):
    sync(template("offer"), template("news"))
    meta.pages = [[template("offer")], [template("news")]]
    meta.while_answering = lambda: meta.answer_raw("Down", 503)
    assert admin.post(SYNC).status_code == 503
    assert names(staff) == ["news", "offer"]


def test_the_sync_is_in_the_audit_log(sync, admin, db):
    sync(template("offer"))
    query = "select user_id, host(ip_address), record_type, details from audit_logs where action = %s"
    counts = {"total": 1, "approved": 1, "added": 1, "changed": 0, "removed": 0}
    assert db.rows(query, "template.synced") == [(admin.user.id, "127.0.0.1", "template", counts)]


def test_two_syncs_are_saved_one_after_the_other(daily_job, db, meta):
    meta.pages = [[template("offer")]]

    async def run():
        jobs = [asyncio.create_task(asyncio.to_thread(daily_job)) for _ in range(3)]
        await asyncio.to_thread(wait_for_locks, db, 3)
        db.rows("select pg_advisory_unlock(%s)", SYNC_LOCK)
        return await asyncio.gather(*jobs)

    db.rows("select pg_advisory_lock(%s)", SYNC_LOCK)
    assert asyncio.run(run()) == [timedelta(days=1)] * 3
    assert db.one("select count(*) from templates") == 1


def test_the_daily_job(daily_job, db, meta, caplog):
    meta.pages = [[template("offer")]]
    assert daily_job() == timedelta(days=1)
    assert db.one("select status from templates") == "APPROVED"
    assert db.one("select count(*) from audit_logs") == 0
    meta.answer_raw("Down", 503)
    assert daily_job() == timedelta(hours=1)
    meta.answer()
    db.rows("alter table templates rename to away")
    try:
        assert daily_job() == timedelta(hours=1)
    finally:
        db.rows("alter table away rename to templates")
    assert "could not be saved" in caplog.text
    assert db.one("select status from templates") == "APPROVED"


def test_who_may_use_the_apis(db, open_browser, staff, meta):
    meta.pages = [[template("offer")]]
    stranger = open_browser("admin")
    assert stranger.get("/templates").status_code == 401
    assert stranger.post(SYNC).status_code == 401
    answer = staff.post(SYNC)
    assert (answer.status_code, error_code(answer)) == (403, "not_allowed")
    assert meta.requests == [] and db.one("select count(*) from templates") == 0


def test_a_sync_needs_the_csrf_token(admin, meta):
    admin.csrf = ""
    assert error_code(admin.post(SYNC)) == "csrf_failed"
    assert meta.requests == []


def test_a_sync_has_a_limit(admin, meta):
    assert [admin.post(SYNC).status_code for _ in range(10)] == [200] * 10
    assert error_code(admin.post(SYNC)) == "too_many_requests"


def test_a_sync_without_settings(app, admin, monkeypatch):
    monkeypatch.setitem(app.state._state, "whatsapp", None)
    assert error_code(admin.post(SYNC)) == "whatsapp_not_set_up"
