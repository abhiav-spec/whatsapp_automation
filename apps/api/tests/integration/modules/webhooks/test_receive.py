"""The two APIs for Meta: nobody else gets in, and nothing is lost or saved twice."""

import json

import httpx
import pytest
from factories import error_code
from fake_meta.server import PHONE_NUMBER_ID, VERIFY_TOKEN

PATH = "/webhooks/whatsapp"

STATUS = {"id": "wamid.1", "status": "sent", "timestamp": "1767225600"}


def saved(db):
    return db.rows("select field, payload from webhook_events order by id")


def verify(address, **changes):
    question = {"hub.mode": "subscribe", "hub.verify_token": VERIFY_TOKEN, "hub.challenge": "1158201444"}
    return httpx.get(address + PATH, params={**question, **changes})


def test_the_setup_check(address, db):
    answer = verify(address)
    assert (answer.status_code, answer.text) == (200, "1158201444")
    assert answer.headers["content-type"].startswith("text/plain")
    wrong = verify(address, **{"hub.verify_token": "wrong"})
    assert (wrong.status_code, error_code(wrong)) == (403, "wrong_token")
    assert VERIFY_TOKEN not in wrong.text
    for change in ({"hub.mode": "other"}, {"hub.challenge": "<script>"}, {"hub.challenge": ""}):
        assert verify(address, **change).status_code == 422


def test_the_setup_check_has_a_limit(address, db):
    answers = [verify(address, **{"hub.verify_token": str(number)}) for number in range(21)]
    assert [answer.status_code for answer in answers] == [403] * 20 + [429]


def test_without_settings_meta_must_try_again_later(app, address, post, db, monkeypatch):
    empty = {"meta_app_secret": None, "webhook_verify_token": None}
    monkeypatch.setitem(app.state._state, "settings", app.state.settings.model_copy(update=empty))
    for answer in (verify(address), post(b"{}")):
        assert (answer.status_code, error_code(answer)) == (503, "webhook_not_set_up")


@pytest.mark.parametrize("signature", [None, "sha256=" + "0" * 64, "x"])
def test_a_false_webhook_is_refused(post, db, signature):
    body = {"entry": [{"changes": [{"value": {"statuses": [STATUS]}}]}]}
    answer = post(json.dumps(body).encode(), signature)
    assert (answer.status_code, error_code(answer)) == (403, "wrong_signature")
    assert saved(db) == []


def test_everything_in_one_webhook_is_saved_once(deliver, db):
    items = {
        "messages": [{"id": "wamid.in", "type": "text", "text": {"body": "Hi"}}],
        "statuses": [STATUS, {**STATUS, "status": "delivered"}],
        "user_preferences": [{"value": "stop", "category": "marketing_messages", "wa_id": "91"}],
    }
    deliver(**items)
    assert [field for field, _ in saved(db)] == ["messages", "statuses", "statuses", "user_preferences"]
    deliver(**items)
    deliver(statuses=[STATUS, STATUS, {**STATUS, "status": "read"}])
    assert len(saved(db)) == 5


def test_news_about_another_number_is_left_out(deliver, db):
    deliver(number="999", statuses=[STATUS])
    assert saved(db) == []


@pytest.mark.parametrize(
    "body", [b"", b"not json", b"[]", b"{}", b"[" * 100_000, b'{"entry": 5}', b"\xff\xfe", b"null"]
)
def test_a_signed_webhook_that_cannot_be_read_is_not_asked_for_again(post, db, body):
    assert post(body).status_code == 200
    assert saved(db) == []


def test_text_that_postgresql_refuses(post, db):
    value = {"metadata": {"phone_number_id": PHONE_NUMBER_ID}}
    value["messages"] = [{"id": "w", "type": "text", "text": {"body": "a\0b \ud83d"}}]
    assert post(json.dumps({"entry": [{"changes": [{"value": value}]}]}).encode()).status_code == 200
    assert saved(db)[0][1]["text"]["body"] == "ab ?"


def test_a_huge_request_is_stopped(post, db):
    answer = post(b"x" * (3 * 1024 * 1024 + 1))
    assert (answer.status_code, error_code(answer)) == (413, "too_large")
    assert post(b"x" * (3 * 1024 * 1024)).status_code == 200


def test_a_thousand_statuses_at_once(deliver, db):
    deliver(statuses=[{**STATUS, "id": f"wamid.{number}"} for number in range(1000)])
    assert db.one("select count(*) from webhook_events") == 1000


def test_a_database_fault_makes_meta_try_again(post, db):
    value = {"metadata": {"phone_number_id": PHONE_NUMBER_ID}, "statuses": [STATUS]}
    db.rows("alter table webhook_events rename to away")
    try:
        answer = post(json.dumps({"entry": [{"changes": [{"value": value}]}]}).encode())
    finally:
        db.rows("alter table away rename to webhook_events")
    assert answer.status_code == 500
