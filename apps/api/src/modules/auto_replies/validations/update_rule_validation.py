"""Changes to an automatic reply."""

from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator

from modules.auto_replies.validations.rule_input import Keywords, Language, ReplyText
from shared.utils.text_types import Name


class UpdateRuleInput(BaseModel):
    """A field that is not sent stays as it is. Keywords are replaced completely."""

    model_config = ConfigDict(extra="forbid")

    name: Name = ""
    reply_text: ReplyText = ""
    keywords: Keywords = []
    language: Language = "en"
    is_active: bool = True

    @model_validator(mode="after")
    def must_change_something(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("Send at least one field.")
        return self
