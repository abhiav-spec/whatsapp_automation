"""Who gets the test message."""

from pydantic import BaseModel, ConfigDict

from shared.utils.phone_util import Phone


class TestCampaignInput(BaseModel):
    __test__ = False  # not a test for pytest
    model_config = ConfigDict(extra="forbid")

    phone: Phone  # must be a saved customer with consent, for example your own number
