"""A new automatic reply."""

from pydantic import BaseModel, ConfigDict

from modules.auto_replies.validations.rule_input import Keywords, Language, ReplyText
from shared.database.models.auto_reply import RuleAction
from shared.utils.text_types import Name


class CreateRuleInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    action: RuleAction
    reply_text: ReplyText
    keywords: Keywords = []
    language: Language = "en"
    is_active: bool = True
