"""Read follow-ups and the messages of their customers."""

from collections import defaultdict
from collections.abc import Collection, Sequence
from uuid import UUID

from sqlalchemy import Row, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from modules.follow_ups.validations.list_follow_ups_validation import ListFollowUpsInput
from shared.database.models.contact import Contact
from shared.database.models.follow_up import FollowUp, FollowUpStatus
from shared.database.models.inbound_message import InboundMessage
from shared.database.models.user import User


async def list_follow_ups(
    db: AsyncSession, filters: ListFollowUpsInput, only_of: UUID | None
) -> tuple[Sequence[Row[tuple[FollowUp, Contact, str | None]]], int]:
    rules = [FollowUp.status == filters.status]
    if only_of is not None:
        rules.append(FollowUp.assigned_to == only_of)
    if filters.assigned_to == "nobody":
        rules.append(FollowUp.assigned_to.is_(None))
    elif filters.assigned_to is not None:
        rules.append(FollowUp.assigned_to == filters.assigned_to)
    total = await db.scalar(select(func.count()).select_from(FollowUp).where(*rules)) or 0
    # Who waits longest comes first. Of the closed ones, the newest.
    is_open = filters.status is FollowUpStatus.OPEN
    order = FollowUp.created_at if is_open else FollowUp.closed_at.desc()
    query = (
        select(FollowUp, Contact, User.name)
        .join(Contact, Contact.id == FollowUp.contact_id)
        .outerjoin(User, User.id == FollowUp.assigned_to)
        .where(*rules)
        .order_by(order, FollowUp.id)
    )
    return (await db.execute(query.offset(filters.offset).limit(filters.page_size))).all(), total


async def newest_messages(
    db: AsyncSession, follow_up_ids: Collection[UUID], limit: int
) -> dict[UUID, list[InboundMessage]]:
    """What each customer wrote, until the follow-up was closed. One query for the whole page."""
    newest_first = (InboundMessage.received_at.desc(), InboundMessage.created_at.desc(), InboundMessage.id)
    ranked = (
        select(
            FollowUp.id.label("follow_up_id"),
            InboundMessage.id.label("message_id"),
            func.row_number().over(partition_by=FollowUp.id, order_by=newest_first).label("place"),
        )
        .join(InboundMessage, InboundMessage.contact_id == FollowUp.contact_id)
        .where(
            FollowUp.id.in_(follow_up_ids),
            or_(FollowUp.closed_at.is_(None), InboundMessage.created_at <= FollowUp.closed_at),
        )
        .subquery()
    )
    query = (
        select(ranked.c.follow_up_id, InboundMessage)
        .join(InboundMessage, InboundMessage.id == ranked.c.message_id)
        .where(ranked.c.place <= limit)
        .order_by(ranked.c.place)
    )
    found: dict[UUID, list[InboundMessage]] = defaultdict(list)
    for follow_up_id, message in await db.execute(query):
        found[follow_up_id].append(message)
    return found


async def count_open(db: AsyncSession, only_of: UUID | None) -> int:
    query = select(func.count()).select_from(FollowUp).where(FollowUp.status == FollowUpStatus.OPEN)
    return await db.scalar(query if only_of is None else query.where(FollowUp.assigned_to == only_of)) or 0
