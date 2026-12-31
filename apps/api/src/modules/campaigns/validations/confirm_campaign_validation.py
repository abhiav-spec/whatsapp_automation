"""When to send."""

from pydantic import AwareDatetime, BaseModel, ConfigDict, field_validator

from modules.campaigns.constants.campaign_constants import LATEST_START
from shared.utils.time_util import now


class ConfirmCampaignInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheduled_at: AwareDatetime | None = None  # with a time zone. Empty means now

    @field_validator("scheduled_at")
    @classmethod
    def must_be_soon(cls, value: AwareDatetime | None) -> AwareDatetime | None:
        if value and not now() < value <= now() + LATEST_START:
            raise ValueError("Choose a time in the next 90 days.")
        return value
