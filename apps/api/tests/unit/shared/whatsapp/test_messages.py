"""What is sent to Meta, and what its errors mean."""

from uuid import UUID

import pytest

from shared.whatsapp.error_codes import RETRIES, send_problem
from shared.whatsapp.payload_builder import template_message

ID = UUID(int=1)


def test_a_template_without_variables():
    message = template_message(ID, "919876543210", "news", "hi", [], {"1": "unused"})
    assert message["template"] == {"name": "news", "language": {"code": "hi"}}
    assert (message["to"], message["biz_opaque_callback_data"]) == ("919876543210", str(ID))


def test_numbered_and_named_variables():
    values = {"1": "Asha", "2": "20%", "name": "Asha"}
    numbered = template_message(ID, "91", "a", "en", ["1", "2"], values)["template"]["components"]
    assert numbered == [
        {"type": "body", "parameters": [{"type": "text", "text": "Asha"}, {"type": "text", "text": "20%"}]}
    ]
    named = template_message(ID, "91", "a", "en", ["name"], values)["template"]["components"]
    assert named[0]["parameters"] == [{"type": "text", "parameter_name": "name", "text": "Asha"}]


@pytest.mark.parametrize(
    ("problem", "codes"),
    [
        ("stop_all", [0, 190, 368, 131031, 131042, 131048]),
        ("pause_campaign", [132000, 132001, 132007, 132015, 132016]),
        ("try_later", [2, 4, 80007, 130429, 131000, 131016, 131056]),
        ("opted_out", [131050]),
        ("this_customer", [130403, 130472, 131021, 131026, 131030, 131047, 131049, 132005, 132012]),
        ("not_known", [None, 1, 3, 10, 100, 200, 133010, 999999]),
    ],
)
def test_what_an_error_means(problem, codes):
    assert {send_problem(code) for code in codes} == {problem}
    assert problem != "try_later" or set(codes) == RETRIES.keys()
