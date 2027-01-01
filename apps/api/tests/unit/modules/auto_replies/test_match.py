"""Which reply fits which message."""

from uuid import uuid4

import pytest

from modules.auto_replies.services.match_keyword_service import find_wish
from shared.database.models.auto_reply import AutoReplyRule, RuleAction
from shared.utils.time_util import now
from shared.whatsapp.payload_reader import Incoming, Person


def rule(name, action, language="en"):
    return AutoReplyRule(id=uuid4(), name=name, action=action, language=language)


OFFER = rule("offer", RuleAction.REPLY_INTERESTED)
PRICE = rule("price", RuleAction.REPLY)
CALL = rule("call", RuleAction.HANDOVER)
SHOP = rule("shop", RuleAction.REPLY)
LEAVE = rule("leave", RuleAction.OPT_OUT)
MENU = rule("menu", RuleAction.MENU)
MENU_HI = rule("menu hi", RuleAction.MENU, "hi")
RULES = [OFFER, PRICE, CALL, SHOP, LEAVE, MENU, MENU_HI]
KEYWORDS = {
    "offer": OFFER,
    "ऑफर": OFFER,
    "price": PRICE,
    "price list": PRICE,
    "call me": CALL,
    "bus stop": SHOP,
    "leave me alone": LEAVE,
}


def wish(text=None, button=None):
    incoming = Incoming("w", now(), Person("919876543210", None), "text", text, button, None)
    return find_wish(incoming, RULES, KEYWORDS)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("OFFER", OFFER),
        ("  offer!! 🎉", OFFER),
        ("ऑफर", OFFER),
        ("price list", PRICE),
        ("Price please", PRICE),
        ("what is the price?", PRICE),
        ("bus stop", SHOP),
        ("offer price call me", CALL),
        ("offer and price", None),  # two wishes
        ("no offer please", None),
        ("I don't want an offer", None),
        ("coffers", None),
        ("I saw your offer yesterday in the shop", None),  # too long to be sure
        ("offer one two three four", OFFER),
        ("offer one two three four five", None),
        (None, None),
    ],
)
def test_keywords(text, expected):
    found = wish(text)
    assert found.rule is expected
    assert not found.is_stop and not found.may_be_stop


@pytest.mark.parametrize("text", ["STOP", "stop offers", "Please stop.", "Don't message me", "मैसेज बंद करो"])
def test_stop_wins(text):
    assert wish(text).is_stop
    assert wish("offer", button=text).is_stop
    assert wish(text, button="offer").is_stop


def test_a_stop_word_of_the_admin():
    found = wish("Leave me alone!")
    assert (found.is_stop, found.rule) == (True, LEAVE)


@pytest.mark.parametrize(
    "text",
    ["stop this offer", "Please don't stop", "I want to unsubscribe from your offer", "offer बंद कर दीजिए"],
)
def test_perhaps_a_stop_is_never_answered_with_an_offer(text):
    found = wish(text)
    assert (found.is_stop, found.may_be_stop, found.rule) == (False, True, None)


def test_a_button_comes_before_its_text():
    assert wish("price", button="offer").rule is OFFER
    assert wish("price", button="abc-123").rule is PRICE


@pytest.mark.parametrize(
    ("text", "expected"), [("Thanks 🙏", True), ("👍", True), ("ठीक है", True), ("thanks for nothing", False)]
)
def test_small_talk(text, expected):
    assert wish(text).is_small_talk is expected


def test_a_photo_is_not_small_talk():
    assert not wish().is_small_talk


def test_the_language():
    assert wish("hello").first(RuleAction.MENU) is MENU
    assert wish("नमस्ते").first(RuleAction.MENU) is MENU_HI
    assert wish("नमस्ते").first(RuleAction.OPT_OUT) is LEAVE  # there is none in Hindi
    assert (
        find_wish(Incoming("w", now(), Person(None, None), "text", "x", None, None), [], {}).first(
            RuleAction.MENU
        )
        is None
    )
