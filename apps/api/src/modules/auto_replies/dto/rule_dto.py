"""One automatic reply."""

from datetime import datetime
from typing import Self
from uuid import UUID

from pydantic import BaseModel

from shared.database.models.auto_reply import AutoReplyRule, RuleAction


class RuleDto(BaseModel):
    id: UUID
    name: str
    language: str
    action: RuleAction
    keywords: list[str]
    reply_text: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def of(cls, rule: AutoReplyRule, keywords: list[str]) -> Self:
        same = cls.model_fields.keys() - {"keywords"}
        return cls(**{name: getattr(rule, name) for name in same}, keywords=sorted(keywords))
