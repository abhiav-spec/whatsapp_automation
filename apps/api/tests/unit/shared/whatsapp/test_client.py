"""What the client makes of Meta's answers, and the WhatsApp settings."""

import asyncio

import pytest
from fake_meta.server import PHONE_NUMBER_ID, TOKEN
from pydantic import ValidationError

from shared.whatsapp import client as client_file
from shared.whatsapp.client import NoAnswer, Refused, create_whatsapp_client
from shared.whatsapp.error_codes import pause_reason


@pytest.fixture
def ask(meta, new_settings, whatsapp_settings):
    async def run():
        whatsapp = create_whatsapp_client(new_settings(**whatsapp_settings))
        try:
            return await whatsapp.get_phone_number()
        finally:
            await whatsapp.close()

    return lambda: asyncio.run(run())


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
    meta.answer(display_phone_number="1\x002", quality_rating="<b>", status=["CONNECTED"])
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
    ],
)
def test_wrong_settings_are_refused_without_showing_them(new_settings, name, value):
    with pytest.raises(ValidationError) as error:
        new_settings(**{name: value})
    assert value not in str(error.value)
