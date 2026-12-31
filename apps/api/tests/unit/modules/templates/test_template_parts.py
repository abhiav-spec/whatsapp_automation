"""Variables, and which templates a campaign can use."""

import pytest

from modules.templates.utils.template_parts_util import button_texts, find_problem, part_text
from modules.templates.utils.template_variables_util import find_variables

BODY = {"type": "BODY", "text": "Hi {{1}}"}


def buttons(*items):
    return {"type": "BUTTONS", "buttons": list(items)}


@pytest.mark.parametrize(
    ("text", "names"),
    [
        ("Hi {{1}}, get {{2}} off.", ["1", "2"]),
        ("{{2}} for {{1}} and {{2}}", ["1", "2"]),
        ("{{10}} {{9}}", ["9", "10"]),
        ("Hi {{ first_name }}, {{order}}", ["first_name", "order"]),
        ("{{b}} {{a}}", ["b", "a"]),
        ("{1} {{}} {{1", []),
        ("", []),
    ],
)
def test_variables(text, names):
    assert find_variables(text) == names


@pytest.mark.parametrize(
    ("parts", "problem"),
    [
        ([BODY], None),
        ([{"type": "body", "text": "Hi"}], None),
        (
            [{"type": "HEADER", "format": "TEXT", "text": "Sale"}, BODY, {"type": "FOOTER", "text": "Bye"}],
            None,
        ),
        (
            [BODY, buttons({"type": "QUICK_REPLY", "text": "Yes"}, {"type": "PHONE_NUMBER", "text": "Call"})],
            None,
        ),
        ([BODY, buttons({"type": "URL", "text": "Shop", "url": "https://example.com"})], None),
        (
            [BODY, buttons({"type": "URL", "text": "Shop", "url": "https://example.com/{{1}}"})],
            "button_variable",
        ),
        ([BODY, buttons({"type": "COPY_CODE", "text": "Copy"})], "not_supported"),
        ([{"type": "HEADER", "format": "TEXT", "text": "For {{1}}"}, BODY], "header_variable"),
        ([{"type": "HEADER", "format": "IMAGE"}, BODY], "header_needs_file"),
        ([{"type": "HEADER"}, BODY], "header_needs_file"),
        ([BODY, {"type": "CAROUSEL", "cards": []}], "not_supported"),
        ([BODY, {"no": "type"}], "not_supported"),
        ([{"type": "FOOTER", "text": "Bye"}], "not_supported"),
        ([], "not_supported"),
    ],
)
def test_which_parts_can_be_used(parts, problem):
    assert find_problem("APPROVED", "MARKETING", parts) == problem


def test_status_and_category():
    for status in ("PENDING", "REJECTED", "PAUSED", "DISABLED", "ARCHIVED", "DELETED", "approved", ""):
        assert find_problem(status, "MARKETING", [BODY]) == "not_approved"
    assert find_problem("APPROVED", "UTILITY", [BODY]) is None
    assert find_problem("APPROVED", "AUTHENTICATION", [BODY]) == "login_code"


def test_strange_parts_do_not_break_the_list():
    parts = [
        {"type": 5},
        {"type": "BUTTONS", "buttons": "x"},
        buttons(None, {"text": 7}),
        {"type": "BODY", "text": 1},
    ]
    assert part_text(parts, "BODY") == ""
    assert button_texts(parts) == [""]
    assert find_problem("APPROVED", "MARKETING", parts) == "not_supported"
