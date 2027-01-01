"""All automatic replies."""

from sqlalchemy.ext.asyncio import AsyncSession

from modules.auto_replies.repositories.rules_repository import all_keywords, list_rules
from shared.database.models.auto_reply import AutoReplyRule


async def list_all_rules(db: AsyncSession) -> list[tuple[AutoReplyRule, list[str]]]:
    async with db.begin():
        keywords = await all_keywords(db)
        return [(rule, keywords.get(rule.id, [])) for rule in await list_rules(db)]
