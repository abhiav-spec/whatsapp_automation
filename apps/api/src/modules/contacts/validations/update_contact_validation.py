"""A new name, or a new set of tags. The number cannot be changed."""

from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator

from modules.contacts.validations.create_contact_validation import TagIds
from shared.utils.text_types import Name


class UpdateContactInput(BaseModel):
    """A field that is not sent stays as it is."""

    model_config = ConfigDict(extra="forbid")

    name: Name | None = None  # null removes the name
    tag_ids: TagIds = set()  # replaces all tags

    @model_validator(mode="after")
    def must_change_something(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("Send a name or tag_ids.")
        return self
