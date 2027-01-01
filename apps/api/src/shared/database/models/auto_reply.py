"""auto_reply_rules, auto_reply_keywords."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import Enum, FetchedValue, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from shared.database.models.base import Base, CreatedAt, UuidKey


class RuleAction(StrEnum):
    OPT_OUT = "opt_out"  # the customer gets no more marketing
    REPLY = "reply"
    REPLY_INTERESTED = "reply_interested"  # and the customer is marked as interested
    HANDOVER = "handover"  # and a person takes over
    MENU = "menu"  # nothing else matched


rule_action_type = Enum(
    RuleAction, name="rule_action", values_callable=lambda values: [v.value for v in values]
)


class AutoReplyRule(Base):
    __tablename__ = "auto_reply_rules"

    id: Mapped[UuidKey]
    name: Mapped[str]
    language: Mapped[str]
    action: Mapped[RuleAction] = mapped_column(rule_action_type)
    reply_text: Mapped[str]
    is_active: Mapped[bool]
    updated_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[datetime] = mapped_column(
        server_default=FetchedValue(), server_onupdate=FetchedValue()
    )


class AutoReplyKeyword(Base):
    __tablename__ = "auto_reply_keywords"

    keyword: Mapped[str] = mapped_column(primary_key=True)  # as simple_text() writes it
    rule_id: Mapped[UUID] = mapped_column(ForeignKey("auto_reply_rules.id"))
