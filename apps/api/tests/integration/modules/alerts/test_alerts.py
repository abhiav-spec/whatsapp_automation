"""Problems for admins."""

from datetime import datetime
from uuid import uuid4

import pytest
from factories import error_code
from fake_meta.server import PHONE_NUMBER_ID


@pytest.fixture
def add_alert(db):
    def add(key, message="A problem") -> str:
        query = "insert into alerts (alert_key, message, details) values (%s, %s, %s) returning id"
        return str(db.one(query, key, message, '{"messages": 3}'))

    return add


def keys(admin, **query):
    answer = admin.get("/alerts", params=query)
    assert answer.status_code == 200, answer.text
    return [alert["key"] for alert in answer.json()["items"]]


def test_list_and_resolve(admin, add_alert, db):
    first = add_alert("failed_tasks", "Some work failed")
    add_alert("webhook_silent")
    assert keys(admin) == ["webhook_silent", "failed_tasks"]
    page = admin.get("/alerts", params={"page": 2, "page_size": 1}).json()
    (alert,) = page["items"]
    assert page["total"] == 2
    del alert["created_at"]
    assert alert == {
        "id": first,
        "key": "failed_tasks",
        "message": "Some work failed",
        "details": {"messages": 3},
        "resolved_at": None,
        "resolved_by_name": None,
    }
    answer = admin.post(f"/alerts/{first}/resolve")
    assert answer.status_code == 200, answer.text
    assert answer.json()["resolved_at"]
    assert keys(admin) == ["webhook_silent"]
    (old,) = admin.get("/alerts", params={"resolved": True}).json()["items"]
    solved = answer.json()
    times = [datetime.fromisoformat(alert.pop("resolved_at")) for alert in (old, solved)]
    assert times[0] == times[1]
    del old["created_at"], solved["created_at"]
    assert old == solved
    assert old["resolved_by_name"] == db.one("select name from users where id = %s", admin.user.id)
    log = "select user_id, record_id, details from audit_logs where action = 'alert.resolved'"
    assert db.rows(log) == [(admin.user.id, first, {"key": "failed_tasks"})]


def test_only_once_and_it_can_come_back(admin, add_alert):
    alert = add_alert("failed_tasks")
    assert admin.post(f"/alerts/{alert}/resolve").status_code == 200
    again = admin.post(f"/alerts/{alert}/resolve")
    assert (again.status_code, error_code(again)) == (422, "already_resolved")
    add_alert("failed_tasks")
    assert keys(admin) == ["failed_tasks"]


def test_not_while_sending_is_paused(admin, add_alert, db):
    alert, other = add_alert("token_expired"), add_alert("failed_tasks")
    db.rows(
        "insert into whatsapp_account (phone_number_id, sending_paused, pause_reason, paused_at)"
        " values (%s, true, 'token_expired', now())",
        PHONE_NUMBER_ID,
    )
    assert error_code(admin.post(f"/alerts/{alert}/resolve")) == "sending_still_paused"
    assert admin.post(f"/alerts/{other}/resolve").status_code == 200
    db.rows("update whatsapp_account set sending_paused = false, pause_reason = null, paused_at = null")
    assert admin.post(f"/alerts/{alert}/resolve").status_code == 200


def test_only_admins(staff, open_browser, add_alert, admin):
    alert = add_alert("failed_tasks")
    for browser, status in ((staff, 403), (open_browser("admin"), 401)):
        assert browser.get("/alerts").status_code == status
        assert browser.post(f"/alerts/{alert}/resolve").status_code == status
    assert error_code(admin.post(f"/alerts/{uuid4()}/resolve")) == "not_found"
    assert error_code(admin.get("/alerts", params={"resolved": "maybe"})) == "wrong_input"
