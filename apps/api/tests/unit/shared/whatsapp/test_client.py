"""What the client makes of Meta's answers, and the WhatsApp settings."""

import asyncio
import json

import pytest
from fake_meta.server import PHONE_NUMBER_ID, TOKEN, template
from pydantic import ValidationError

from shared.whatsapp import client as client_file
from shared.whatsapp.client import NoAnswer, Refused, create_whatsapp_client
from shared.whatsapp.error_codes import pause_reason


@pytest.fixture
def ask(meta, new_settings, whatsapp_settings):
    async def run(question):
        whatsapp = create_whatsapp_client(new_settings(**whatsapp_settings))
        try:
            return await getattr(whatsapp, question)()
        finally:
            await whatsapp.close()

    return lambda question="get_phone_number": asyncio.run(run(question))


def test_the_question_to_meta(ask, meta):
    ask()
    assert meta.requests == [
        {
            "path": f"/v25.0/{PHONE_NUMBER_ID}",
            "fields": {
                "display_phone_number",
                "quality_rating",
                "status",
                "whatsapp_business_manager_messaging_limit",
            },
            "authorization": f"Bearer {TOKEN}",
        }
    ]


@pytest.mark.parametrize(
    ("tier", "limit", "unlimited"),
    [
        ("TIER_50", 50, False),
        ("TIER_250", 250, False),
        ("TIER_2K", 2000, False),
        ("TIER_10K", 10000, False),
        ("TIER_100K", 100000, False),
        ("TIER_UNLIMITED", None, True),
        ("TIER_NOT_SET", None, False),
        ("UNTIERED", None, False),
        ("TIER_0", None, False),
        ("TIER_9999999999999", None, False),
        ("TIER_250 or more", None, False),
        (250, None, False),
        (None, None, False),
    ],
)
def test_the_daily_limit(ask, meta, tier, limit, unlimited):
    meta.answer(whatsapp_business_manager_messaging_limit=tier)
    number = ask()
    assert (number.daily_limit, number.is_unlimited) == (limit, unlimited)


def test_strange_values_are_left_out(ask, meta):
    meta.answer(display_phone_number="1\x072", quality_rating="<b>", status=["CONNECTED"])
    number = ask()
    assert (number.display_phone, number.quality_rating, number.status) == (None, None, None)


@pytest.mark.parametrize(
    ("body", "status"),
    [
        ("<html>Down</html>", 502),
        ("", 200),
        ("[]", 200),
        ("null", 200),
        ("{}", 200),
        ('{"id": "999999"}', 200),
        (f'{{"id": "{PHONE_NUMBER_ID}"}}', 500),
    ],
)
def test_an_answer_without_sense_is_no_answer(ask, meta, body, status):
    meta.answer_raw(body, status)
    with pytest.raises(NoAnswer):
        ask()


def test_the_token_does_not_follow_a_redirect(ask, meta):
    meta.answer_raw('{"id": "x"}', 302)
    with pytest.raises(NoAnswer):
        ask()
    assert len(meta.requests) == 1


def test_a_slow_answer(ask, meta, monkeypatch):
    monkeypatch.setattr(client_file, "TIMEOUT", 0.2)
    meta.delay = 1
    with pytest.raises(NoAnswer) as slow:
        ask()
    assert (
        slow.value.__cause__ is None and slow.value.__suppress_context__
    )  # the original error holds the request with the token


@pytest.mark.parametrize("error", ['"text"', "null", "{}", '{"code": "190"}', '{"code": true}'])
def test_an_error_without_a_usable_code(ask, meta, error):
    meta.answer_raw(f'{{"error": {error}}}', 400)
    with pytest.raises(Refused) as refused:
        ask()
    assert refused.value.code is None


def test_the_error_never_holds_meta_text(ask, meta):
    meta.fail(190, 401)
    with pytest.raises(Refused) as refused:
        ask()
    assert (refused.value.code, str(refused.value)) == (190, "Meta error 190")


def test_which_errors_stop_all_sending():
    stops = {0: "token_expired", 190: "token_expired", 131042: "payment_problem"}
    stops |= {368: "account_restricted", 131031: "account_restricted", 131048: "number_restricted"}
    assert {code: pause_reason(code) for code in stops} == stops
    for code in (None, 1, 4, 10, 100, 80007, 130429, 131000, 131026, 131049, 131056):
        assert pause_reason(code) is None


def test_the_api_starts_without_whatsapp_settings(new_settings, whatsapp_settings):
    settings = new_settings()
    assert settings.missing_whatsapp_settings == [
        "WHATSAPP_ACCESS_TOKEN",
        "WHATSAPP_PHONE_NUMBER_ID",
        "WHATSAPP_MESSAGING_ACCOUNT_ID",
        "GRAPH_API_VERSION",
    ]
    assert settings.graph_api_address == "https://graph.facebook.com"
    assert create_whatsapp_client(settings) is None
    assert TOKEN not in repr(new_settings(**whatsapp_settings))


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("whatsapp_access_token", "two words"),
        ("whatsapp_access_token", "line\nbreak"),
        ("whatsapp_phone_number_id", "+1 555 000 0001"),
        ("whatsapp_phone_number_id", "123456/../me"),
        ("whatsapp_messaging_account_id", "abc"),
        ("graph_api_version", "26.0"),
        ("graph_api_version", "v25.0/me"),
        ("graph_api_address", "http://example.com"),
        ("rabbitmq_url", "http://user:pass@host/"),
        ("rabbitmq_url", "amqp:///no-host"),
    ],
)
def test_wrong_settings_are_refused_without_showing_them(new_settings, name, value):
    with pytest.raises(ValidationError) as error:
        new_settings(**{name: value})
    assert value not in str(error.value)


def test_templates_are_read_page_by_page(ask, meta):
    meta.pages = [[template("a"), template("b")], [], [template("c", "नमस्ते {{1}} 🎉")]]
    found = ask("get_templates")
    assert [item.name for item in found] == ["a", "b", "c"]
    assert found[2].components == [{"type": "BODY", "text": "नमस्ते {{1}} 🎉"}]
    assert [request.get("after") for request in meta.requests] == [None, "1", "2"]
    assert {(request["path"], request["limit"]) for request in meta.requests} == {
        ("/v25.0/200000000000002/message_templates", "100")
    }
    assert meta.requests[0]["fields"] == {"id", "name", "language", "category", "status", "components"}
    assert meta.requests[0]["authorization"] == f"Bearer {TOKEN}"


@pytest.mark.parametrize(
    "answer",
    [
        {},
        {"data": None},
        {"data": [None]},
        {"data": [template(status=None)]},
        {"data": [template(name="")]},
        {"data": [template(components=None)]},
        {"data": [template(components=["BODY"])]},
        {"data": [template(body="zero \x00 byte")]},
        {"data": [template(body="half \ud83d character")]},
        {"data": [], "paging": {"next": "x"}},
        {"data": [], "paging": {"next": "x", "cursors": {"after": "same"}}},
    ],
)
def test_an_incomplete_list_of_templates_is_refused(ask, meta, answer):
    meta.answer_raw(json.dumps(answer))
    with pytest.raises(NoAnswer):
        ask("get_templates")
    assert len(meta.requests) <= 2


def test_reading_templates_ends(ask, meta, monkeypatch):
    monkeypatch.setattr(client_file, "MAX_PAGES", 3)
    meta.pages = [[]] * 4
    with pytest.raises(NoAnswer, match="Too many"):
        ask("get_templates")
    meta.pages = [[]] * 3
    assert ask("get_templates") == []


def test_an_error_on_a_later_page_is_passed_on(ask, meta):
    meta.pages = [[template()], [template("b")]]
    meta.while_answering = lambda: meta.fail(4)
    with pytest.raises(Refused):
        ask("get_templates")


def test_a_message_goes_to_our_number_with_the_token(meta, new_settings, whatsapp_settings):
    async def run():
        whatsapp = create_whatsapp_client(new_settings(**whatsapp_settings))
        try:
            return await whatsapp.send({"to": "91"})
        finally:
            await whatsapp.close()

    assert asyncio.run(run()) == "wamid.1"
    assert meta.sent == [{"to": "91"}]
    assert meta.requests == [
        {"path": f"/v25.0/{PHONE_NUMBER_ID}/messages", "authorization": f"Bearer {TOKEN}"}
    ]
