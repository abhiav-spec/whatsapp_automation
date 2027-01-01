"""Example replies for the test number. Real ones are written by an admin."""

from sqlalchemy.ext.asyncio import AsyncSession

from modules.auto_replies.services.create_rule_service import create_rule
from modules.auto_replies.validations.create_rule_validation import CreateRuleInput
from shared.database.models.auto_reply import RuleAction
from shared.errors.app_errors import RuleBroken

EXAMPLES = [
    CreateRuleInput(
        name="Example: offer",
        action=RuleAction.REPLY_INTERESTED,
        keywords=["offer", "offers"],
        reply_text="This is an example. Here the admin writes this week's offer.",
    ),
    CreateRuleInput(
        name="Example: price",
        action=RuleAction.REPLY_INTERESTED,
        keywords=["price", "price list", "rate"],
        reply_text="This is an example. Here the admin writes the link to the price list.",
    ),
    CreateRuleInput(
        name="Example: address and time",
        action=RuleAction.REPLY,
        keywords=["location", "address", "time", "timing"],
        reply_text="This is an example. Here the admin writes the address and the opening hours.",
    ),
    CreateRuleInput(
        name="Example: a person",
        action=RuleAction.HANDOVER,
        keywords=["help", "call me", "call"],
        reply_text="Our team will contact you.",
    ),
    CreateRuleInput(
        name="Example: menu",
        action=RuleAction.MENU,
        reply_text="Please choose and reply with one word: OFFER, PRICE, LOCATION or HELP.",
    ),
]


async def add_example_replies(db: AsyncSession) -> list[str]:
    """Add those that do not clash with a reply that exists. Return their names."""
    added = []
    for example in EXAMPLES:
        try:
            await create_rule(db, None, example, None)
        except RuleBroken:
            continue
        added.append(example.name)
    return added
