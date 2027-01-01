"""Rules that hold for every automatic reply, new or changed."""

from collections.abc import Collection, Iterator
from contextlib import contextmanager

from sqlalchemy.exc import IntegrityError

from shared.database.errors import broken_rule
from shared.database.models.auto_reply import AutoReplyRule, RuleAction
from shared.errors.app_errors import RuleBroken
from shared.utils.stop_word_util import is_stop

TAKEN = {
    "auto_reply_keywords_pkey": ("keyword_taken", "Another reply already uses one of these keywords."),
    "auto_reply_one_menu": ("menu_exists", "There is already a menu in this language. Change that one."),
}


def check_rule(rule: AutoReplyRule, keywords: Collection[str]) -> None:
    if rule.action is RuleAction.OPT_OUT:
        if not rule.is_active:
            raise RuleBroken("The reply to STOP cannot be switched off.", code="stop_always_on")
    elif any(map(is_stop, keywords)):
        raise RuleBroken("A customer who writes this wants to stop all offers.", code="keyword_means_stop")
    if rule.action is RuleAction.MENU:
        if keywords:
            raise RuleBroken("The menu has no keywords. It is sent when nothing matches.", code="no_keywords")
    elif rule.is_active and not keywords:
        raise RuleBroken("Add at least one keyword.", code="keyword_needed")


@contextmanager
def explain_taken() -> Iterator[None]:
    """The database decides, so two admins at the same moment are safe too."""
    try:
        yield
    except IntegrityError as error:
        name = broken_rule(error)
        if name not in TAKEN:
            raise
        code, message = TAKEN[name]
        raise RuleBroken(message, code=code) from None
