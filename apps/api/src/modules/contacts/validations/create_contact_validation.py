"""The new customer's number, name and tags."""

from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from shared.utils.phone_util import Phone
from shared.utils.text_types import Name

TagIds = Annotated[set[UUID], Field(max_length=20)]


class CreateContactInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    phone: Annotated[Phone, Field(examples=["98765 43210"])]
    name: Name | None = None
    tag_ids: TagIds = set()
