"""What was agreed with the customer."""

from pydantic import BaseModel, ConfigDict

from shared.utils.text_types import Note


class CloseFollowUpInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: Note
