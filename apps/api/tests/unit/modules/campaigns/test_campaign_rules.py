"""Input rules, cost and values for each customer."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from modules.campaigns.utils.cost_util import estimate_cost
from modules.campaigns.utils.message_values_util import missing_variables, values_for
from modules.campaigns.validations.campaign_input import Audience, Variable
from modules.campaigns.validations.confirm_campaign_validation import ConfirmCampaignInput
from modules.campaigns.validations.create_campaign_validation import CreateCampaignInput
from modules.templates.utils.template_variables_util import fill_variables

NAME = Variable(use="customer_name", text="friend")
DISCOUNT = Variable(use="text", text="20%")


def test_cost_is_with_gst():
    rate = Decimal("0.8631")
    assert estimate_cost(0, rate) == Decimal("0.00")
    assert estimate_cost(1, rate) == Decimal("1.02")
    assert estimate_cost(800, rate) == Decimal("814.77")


def test_values_for_a_customer():
    variables = {"1": NAME, "2": DISCOUNT, "3": DISCOUNT}
    assert values_for(["1", "2"], variables, "Asha") == {"1": "Asha", "2": "20%"}
    assert values_for(["1"], variables, "Asha      Rao") == {"1": "Asha Rao"}
    for empty in (None, "", "  "):
        assert values_for(["1"], variables, empty) == {"1": "friend"}
    assert values_for(["1", "9"], variables, None) == {"1": "friend"}
    assert missing_variables(["1", "9"], variables) == ["9"]


def test_the_text_is_filled_once():
    assert (
        fill_variables("Hi {{1}}, {{ 2 }} off {{3}}", {"1": "{{2}}", "2": "20%"}) == "Hi {{2}}, 20% off {{3}}"
    )


@pytest.mark.parametrize("text", ["", "   ", "two\nlines", "a\tb", "five     spaces", "x" * 201, "zero\x00"])
def test_text_that_meta_refuses(text):
    with pytest.raises(ValidationError):
        Variable(use="text", text=text)


def test_good_text():
    assert Variable(use="text", text="  50% छूट 🎉 a    b ").text == "50% छूट 🎉 a    b"


def test_audience_is_one_choice():
    assert Audience().is_empty
    assert not Audience(all_customers=True).is_empty
    assert not Audience(tag_ids={uuid4()}).is_empty
    with pytest.raises(ValidationError):
        Audience(all_customers=True, tag_ids={uuid4()})
    with pytest.raises(ValidationError):
        CreateCampaignInput(name="A", template_id=uuid4(), variables={"bad name": NAME})


def test_when_a_campaign_can_start():
    now = datetime.now(UTC)
    assert ConfirmCampaignInput().scheduled_at is None
    ConfirmCampaignInput(scheduled_at=now + timedelta(days=89))
    for wrong in (now - timedelta(seconds=1), now + timedelta(days=91), datetime(2099, 1, 1)):  # noqa: DTZ001
        with pytest.raises(ValidationError):
            ConfirmCampaignInput(scheduled_at=wrong)
