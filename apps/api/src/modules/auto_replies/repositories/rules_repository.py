"""Rules and their keywords."""

from collections import defaultdict
from collections.abc import Collection, Sequence
from uuid import UUID

from sqlalchemy import delete, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.auto_reply import AutoReplyKeyword, AutoReplyRule


async def list_rules(db: AsyncSession, *, only_active: bool = False) -> Sequence[AutoReplyRule]:
    """The oldest first."""
    query = select(AutoReplyRule).order_by(AutoReplyRule.created_at, AutoReplyRule.id)
    return (await db.scalars(query.where(AutoReplyRule.is_active) if only_active else query)).all()


async def lock_rule(db: AsyncSession, rule_id: UUID) -> AutoReplyRule | None:
    return await db.scalar(select(AutoReplyRule).where(AutoReplyRule.id == rule_id).with_for_update())


async def all_keywords(db: AsyncSession) -> dict[UUID, list[str]]:
    found: dict[UUID, list[str]] = defaultdict(list)
    for rule_id, keyword in await db.execute(select(AutoReplyKeyword.rule_id, AutoReplyKeyword.keyword)):
        found[rule_id].append(keyword)
    return found


async def keywords_of(db: AsyncSession, rule_id: UUID) -> list[str]:
    return list(await db.scalars(select(AutoReplyKeyword.keyword).where(AutoReplyKeyword.rule_id == rule_id)))


async def replace_keywords(db: AsyncSession, rule_id: UUID, keywords: Collection[str]) -> None:
    await db.execute(delete(AutoReplyKeyword).where(AutoReplyKeyword.rule_id == rule_id))
    if keywords:
        rows = [{"keyword": keyword, "rule_id": rule_id} for keyword in keywords]
        await db.execute(insert(AutoReplyKeyword), rows)
