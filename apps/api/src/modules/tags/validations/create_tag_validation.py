"""The name of a new tag."""

from pydantic import BaseModel, ConfigDict

from shared.utils.text_types import TagName


class CreateTagInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: TagName
