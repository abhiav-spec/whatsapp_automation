"""What does the customer want? Nothing is changed here."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from modules.auto_replies.constants.auto_reply_constants import (
    NO_WORDS,
    SMALL_TALK,
    WORDS_IN_A_SHORT_MESSAGE,
)
from modules.auto_replies.repositories.rules_repository import all_keywords, list_rules
from shared.database.models.auto_reply import AutoReplyRule, RuleAction
from shared.utils.simple_text_util import has_phrase, simple_text
from shared.utils.stop_word_util import is_stop, may_be_stop
from shared.whatsapp.payload_reader import Incoming


@dataclass(frozen=True)
class Wish:
    rules: Sequence[AutoReplyRule]  # all that are switched on
    language: str
    rule: AutoReplyRule | None = None  # the one that matches
    is_stop: bool = False
    may_be_stop: bool = False
    is_small_talk: bool = False

    def first(self, action: RuleAction) -> AutoReplyRule | None:
        """In the customer's language, or else in the other one."""
        found = [rule for rule in self.rules if rule.action is action]
        return next((rule for rule in found if rule.language == self.language), found[0] if found else None)


async def read_wish(db: AsyncSession, incoming: Incoming) -> Wish:
    rules = await list_rules(db, only_active=True)
    keywords = await all_keywords(db)
    by_keyword = {keyword: rule for rule in rules for keyword in keywords.get(rule.id, ())}
    return find_wish(incoming, rules, by_keyword)


def find_wish(
    incoming: Incoming, rules: Sequence[AutoReplyRule], by_keyword: Mapping[str, AutoReplyRule]
) -> Wish:
    said = [text for text in (incoming.button_payload, incoming.text) if text]
    language = "hi" if any("\u0900" <= letter <= "\u097f" for text in said for letter in text) else "en"
    simple = [simple_text(text) for text in said]
    exact = [by_keyword[text] for text in simple if text in by_keyword]
    if any(map(is_stop, said)) or any(rule.action is RuleAction.OPT_OUT for rule in exact):
        rule = next((rule for rule in exact if rule.action is RuleAction.OPT_OUT), None)
        return Wish(rules, language, rule, is_stop=True)
    if exact:
        return Wish(rules, language, exact[0])
    if any(map(may_be_stop, said)):
        return Wish(rules, language, may_be_stop=True)
    rule = next(filter(None, (_inside(text, by_keyword) for text in simple)), None)
    # Only emoji, or only "thanks".
    is_small_talk = bool(said) and all(not text or text in SMALL_TALK for text in simple)
    return Wish(rules, language, rule, is_small_talk=is_small_talk)


def _inside(text: str, by_keyword: Mapping[str, AutoReplyRule]) -> AutoReplyRule | None:
    """ "Price please" means PRICE. With two different wishes we do not guess, but a person always wins."""
    words = text.split()
    if len(words) > WORDS_IN_A_SHORT_MESSAGE or NO_WORDS.intersection(words):
        return None
    found = {rule.id: rule for keyword, rule in by_keyword.items() if has_phrase(text, keyword)}
    handover = [rule for rule in found.values() if rule.action is RuleAction.HANDOVER]
    if handover:
        return handover[0]
    return next(iter(found.values())) if len(found) == 1 else None
