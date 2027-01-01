"""Signature, reading what Meta sends, STOP words and repeated events."""

import hashlib
import hmac
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from modules.webhooks.utils.clean_json_util import clean_json
from modules.webhooks.utils.event_key_util import event_key
from modules.webhooks.utils.stop_word_util import is_stop
from shared.whatsapp.payload_reader import (
    Person,
    items_of,
    read_incoming,
    read_preference,
    read_status,
)
from shared.whatsapp.signature import is_from_meta


def test_the_signature():
    body = '{"a": "नमस्ते"}'.encode()
    good = "sha256=" + hmac.new(b"secret", body, hashlib.sha256).hexdigest()
    assert is_from_meta(body, good, "secret")
    for wrong in (None, "", "sha256=", good[7:], good[:-1], good.upper(), "sha1=" + good[7:], "नमस्ते"):
        assert not is_from_meta(body, wrong, "secret")
    assert not is_from_meta(body + b" ", good, "secret")
    assert not is_from_meta(body, good, "other")


def webhook(value, number="1"):
    return {"entry": [{"changes": [{"value": {"metadata": {"phone_number_id": number}, **value}}]}]}


def test_every_item_of_a_webhook():
    first = webhook({"messages": [{"id": "a"}, {"id": "b"}], "statuses": [{"id": "c"}]})
    second = webhook({"user_preferences": [{"value": "stop"}]})
    both = {"entry": first["entry"] + second["entry"]}
    names = [("messages", {"id": "a"}), ("messages", {"id": "b"}), ("statuses", {"id": "c"})]
    assert list(items_of(both, "1")) == [*names, ("user_preferences", {"value": "stop"})]
    assert list(items_of(both, None)) == list(items_of(both, "1"))
    assert list(items_of(both, "2")) == []


@pytest.mark.parametrize(
    "strange",
    [None, [], "x", 5, {}, {"entry": "x"}, {"entry": [None, {"changes": [None, {"value": "x"}]}]}]
    + [webhook({"messages": "x"}), webhook({"messages": [None, 5]}), {"entry": [{"changes": [{}]}]}],
)
def test_a_strange_webhook_has_no_items(strange):
    assert list(items_of(strange, "1")) == []


def test_a_status():
    own = "0191a5a0-0000-7000-8000-000000000001"
    report = read_status(
        {
            "id": "wamid.1",
            "status": "failed",
            "timestamp": "1767225600",
            "recipient_id": "919876543210",
            "recipient_user_id": "IN.1",
            "biz_opaque_callback_data": own,
            "errors": [{"code": 131026, "title": "x"}],
        }
    )
    assert (report.wamid, report.status, report.error_code) == ("wamid.1", "failed", 131026)
    assert (report.message_id, report.person) == (UUID(own), Person("919876543210", "IN.1"))
    assert report.happened_at == datetime(2026, 1, 1, tzinfo=UTC)
    bare = read_status(
        {"id": "w", "status": "sent", "biz_opaque_callback_data": "x", "errors": [{"code": "1"}]}
    )
    assert (bare.message_id, bare.error_code, bare.person) == (None, None, Person(None, None))
    assert read_status({"id": "w"}) is None and read_status({"status": "sent", "id": 5}) is None


@pytest.mark.parametrize("time", [None, "x", "99999999999999999999", "-99999999999999", [], "9999999999"])
def test_an_impossible_time_becomes_now(time):
    happened = read_status({"id": "w", "status": "sent", "timestamp": time}).happened_at
    assert abs(datetime.now(UTC) - happened) < timedelta(seconds=5)


@pytest.mark.parametrize(
    ("item", "text", "button"),
    [
        ({"type": "text", "text": {"body": "Hi"}}, "Hi", None),
        ({"type": "button", "button": {"text": "Price", "payload": "PRICE"}}, "Price", "PRICE"),
        ({"type": "interactive", "interactive": {"button_reply": {"id": "a", "title": "Yes"}}}, "Yes", "a"),
        ({"type": "interactive", "interactive": {"list_reply": {"id": "b", "title": "No"}}}, "No", "b"),
        ({"type": "image", "image": {"caption": "Look"}}, "Look", None),
        ({"type": "audio", "audio": {}}, None, None),
        ({"type": "text", "text": "x"}, None, None),
        ({"type": "text"}, None, None),
        ({}, None, None),
    ],
)
def test_an_incoming_message(item, text, button):
    incoming = read_incoming({"id": "w", "from": "91", **item})
    assert (incoming.text, incoming.button_payload, incoming.person.phone) == (text, button, "91")


def test_long_text_and_the_answered_message():
    item = {"id": "w", "type": "text", "text": {"body": "x" * 9999}, "context": {"id": "wamid.5"}}
    incoming = read_incoming(item)
    assert (len(incoming.text), incoming.answers_wamid) == (4096, "wamid.5")
    assert read_incoming({"type": "text"}) is None


def test_a_preference():
    item = {
        "category": "marketing_messages",
        "value": "stop",
        "wa_id": "91",
        "user_id": "IN.1",
        "timestamp": 1,
    }
    assert read_preference(item).value == "stop"
    assert read_preference(item).person == Person("91", "IN.1")
    assert read_preference({**item, "category": "other"}) is None
    assert read_preference({**item, "value": None}) is None


@pytest.mark.parametrize(
    "text",
    ["STOP", "stop", " Stop. ", "*STOP*", "STOP!!! 🙏", "S\u200bTOP", "ＳＴＯＰ", "Stop   all", "UNSUBSCRIBE"]
    + ["बंद करो", "बंद करें।", "रोको", "Band karo", "opt-out"],
)
def test_a_stop(text):
    assert is_stop(text)


@pytest.mark.parametrize(
    "text",
    [None, "", "🛑", "don't stop", "stop by tomorrow", "bus stop", "non-stop", "बंद", "S T O P", "stopped"],
)
def test_not_a_stop(text):
    assert not is_stop(text)


def test_the_same_news_has_the_same_key():
    sent = event_key("statuses", {"id": "w", "status": "sent", "timestamp": "1"})
    assert sent == event_key("statuses", {"status": "sent", "id": "w", "timestamp": "2"})
    assert sent != event_key("statuses", {"id": "w", "status": "read"})
    assert event_key("messages", {"id": "w"}) != event_key("statuses", {"id": "w"})
    stop, resume = ({"wa_id": "919876543210", "value": value} for value in ("stop", "resume"))
    assert event_key("user_preferences", stop) != event_key("user_preferences", resume)
    assert "9876543210" not in event_key("user_preferences", stop)


def test_json_that_postgresql_can_save():
    assert clean_json({"a\0": ["b\0", 5, None, {"c": "half \ud83d"}]}) == {
        "a": ["b", 5, None, {"c": "half ?"}]
    }
