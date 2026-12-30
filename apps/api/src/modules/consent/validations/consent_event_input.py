"""Fields shared by all three consent APIs."""

from datetime import UTC, datetime, timedelta
from typing import Annotated, Self

from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from modules.consent.constants.consent_sources import ConsentSource
from shared.utils.text_types import Note

EARLIEST = datetime(2000, 1, 1, tzinfo=UTC)
CLOCK_DIFFERENCE = timedelta(minutes=5)  # a user's computer can be a little fast


def _must_be_past(moment: datetime) -> datetime:
    if not EARLIEST <= moment <= datetime.now(UTC) + CLOCK_DIFFERENCE:
        raise ValueError("The date cannot be in the future or before 2000.")
    return moment


PastMoment = Annotated[
    AwareDatetime, AfterValidator(_must_be_past), Field(examples=["2026-12-29T15:30:00+05:30"])
]


class ConsentEventInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: ConsentSource
    occurred_at: PastMoment | None = None  # when the customer said it; now, if not sent
    proof_note: Note | None = None  # such as "Bill 1042"; never put a name or number here

    @model_validator(mode="after")
    def other_needs_a_note(self) -> Self:
        if self.source is ConsentSource.OTHER and self.proof_note is None:
            raise ValueError("Write a proof_note when the source is other.")
        return self
