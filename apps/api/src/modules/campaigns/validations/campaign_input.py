"""Name, template, variables and audience of a campaign."""

from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

VariableName = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_]{1,50}$")]
# Meta refuses new lines, tabs and more than 4 spaces in a row.
VariableText = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=200, pattern=r"^(?: {0,4}[^\x00-\x20\x7f])+$"
    ),
]


class Variable(BaseModel):
    """What fills one gap in the template."""

    model_config = ConfigDict(extra="forbid")

    use: Literal["customer_name", "text"]
    text: VariableText  # the text itself, or what a customer without a name sees


class Audience(BaseModel):
    model_config = ConfigDict(extra="forbid")

    all_customers: bool = False
    tag_ids: Annotated[set[UUID], Field(max_length=50)] = set()
    match: Literal["any", "all"] = "any"  # at least one of the tags, or every tag

    @model_validator(mode="after")
    def one_choice(self) -> Self:
        if self.all_customers and self.tag_ids:
            raise ValueError("Choose all customers or tags, not both.")
        return self

    @property
    def is_empty(self) -> bool:
        return not self.all_customers and not self.tag_ids


Variables = Annotated[dict[VariableName, Variable], Field(max_length=30)]
