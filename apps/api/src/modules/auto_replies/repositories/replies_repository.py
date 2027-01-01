"""The replies, which are saved with the message of the customer."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import false, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from shared.database.models.auto_reply import AutoReplyRule, RuleAction
from shared.database.models.inbound_message import InboundMessage, ReplyStatus


def _same_person(message: InboundMessage):
    if message.contact_id:
        return InboundMessage.contact_id == message.contact_id
    # Somebody who is not in our list. An empty value must not match all the other empty ones.
    same = [
        column == value
        for column, value in (
            (InboundMessage.from_phone, message.from_phone),
            (InboundMessage.from_user_id, message.from_user_id),
        )
        if value
    ]
    return InboundMessage.contact_id.is_(None) & or_(false(), *same)


async def wait_for_my_turn(db: AsyncSession, who: str) -> None:
    """One message after the other for a person without a customer row that could be locked."""
    await db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:who, 0))"), {"who": who})


async def count_replies(db: AsyncSession, message: InboundMessage, since: datetime) -> int:
    query = select(func.count()).select_from(InboundMessage)
    rules = (InboundMessage.created_at > since, InboundMessage.reply_status != ReplyStatus.NONE)
    return await db.scalar(query.where(_same_person(message), *rules)) or 0


async def last_action(db: AsyncSession, message: InboundMessage, since: datetime) -> RuleAction | None:
    """What the newest earlier message led to. This one has no rule yet, so it is not found."""
    query = (
        select(AutoReplyRule.action)
        .join(InboundMessage, InboundMessage.rule_id == AutoReplyRule.id)
        .where(_same_person(message), InboundMessage.created_at > since)
        .order_by(InboundMessage.created_at.desc())
        .limit(1)
    )
    return await db.scalar(query)


async def find_reply(db: AsyncSession, reply_id: UUID | None, wamid: str) -> tuple[UUID, UUID | None] | None:
    """The message of the customer that we answered, and the customer."""
    query = select(InboundMessage.id, InboundMessage.contact_id)
    for rule in (InboundMessage.id == reply_id, InboundMessage.reply_wamid == wamid):
        if found := (await db.execute(query.where(rule))).tuples().one_or_none():
            return found
    return None


async def contact_of_reply(db: AsyncSession, reply_id: UUID) -> UUID | None:
    return await db.scalar(select(InboundMessage.contact_id).where(InboundMessage.id == reply_id))


async def lock_reply(db: AsyncSession, reply_id: UUID) -> InboundMessage:
    query = select(InboundMessage).where(InboundMessage.id == reply_id).with_for_update()
    return (await db.scalars(query.execution_options(populate_existing=True))).one()


async def mark_stuck(db: AsyncSession, before: datetime) -> int:
    change = update(InboundMessage).where(
        InboundMessage.reply_status == ReplyStatus.SENDING, InboundMessage.created_at < before
    )
    result = await db.execute(
        change.values(reply_status=ReplyStatus.UNKNOWN), execution_options={"synchronize_session": False}
    )
    return result.rowcount
