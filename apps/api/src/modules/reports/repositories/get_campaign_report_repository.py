"""Count the messages of one campaign, and what came back. Test messages never count."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import ColumnElement, Row, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from modules.reports.constants.report_constants import ANSWERS_WITHIN
from shared.constants.consent import ConsentAction
from shared.database.models.consent import ConsentEvent
from shared.database.models.contact import Contact
from shared.database.models.inbound_message import InboundMessage
from shared.database.models.message import Message, MessageStatus
from shared.database.models.user import User

NOT_RECEIVED = (MessageStatus.QUEUED, MessageStatus.SKIPPED, MessageStatus.FAILED)


async def count_results(
    db: AsyncSession, campaign_id: UUID
) -> Sequence[Row[tuple[MessageStatus, str | None, int | None, int]]]:
    """All numbers from one query, so they fit together even while messages go out."""
    parts = (Message.status, Message.skip_reason, Message.error_code)
    query = select(*parts, func.count()).where(Message.campaign_id == campaign_id, ~Message.is_test)
    return (await db.execute(query.group_by(*parts))).all()


async def count_who_replied(db: AsyncSession, campaign_id: UUID) -> int:
    return await _count_customers(db, campaign_id, InboundMessage.contact_id, InboundMessage.received_at)


async def count_who_opted_out(db: AsyncSession, campaign_id: UUID) -> int:
    is_stop = ConsentEvent.action == ConsentAction.OPTED_OUT
    return await _count_customers(db, campaign_id, ConsentEvent.contact_id, ConsentEvent.occurred_at, is_stop)


async def _count_customers(
    db: AsyncSession, campaign_id: UUID, contact_id, happened_at, *rules: ColumnElement[bool]
) -> int:
    """It counts for the last campaign before it, so never for two campaigns."""
    later = aliased(Message)
    # Meta gives its times in whole seconds.
    sent_at, later_sent_at = (func.date_trunc("second", m.send_started_at) for m in (Message, later))
    newer_campaign = (
        select(later.id)
        .where(
            later.contact_id == Message.contact_id,
            ~later.is_test,
            later.status.not_in(NOT_RECEIVED),
            later.send_started_at > Message.send_started_at,
            later_sent_at <= happened_at,
        )
        .exists()
    )
    query = (
        select(func.count(Message.contact_id.distinct()))
        .join_from(Message, happened_at.class_, contact_id == Message.contact_id)
        .where(
            Message.campaign_id == campaign_id,
            ~Message.is_test,
            Message.status.not_in(NOT_RECEIVED),
            happened_at >= sent_at,
            happened_at < sent_at + ANSWERS_WITHIN,
            ~newer_campaign,
            *rules,
        )
    )
    return await db.scalar(query) or 0


async def name_of_user(db: AsyncSession, user_id: UUID) -> str:
    return await db.scalar(select(User.name).where(User.id == user_id)) or ""


async def list_messages(db: AsyncSession, campaign_id: UUID) -> Sequence[Row]:
    """One row for each customer, for the CSV file. Erased customers have no name and number."""
    query = (
        select(
            Contact.name,
            Contact.phone,
            Message.status,
            Message.skip_reason,
            Message.error_code,
            Message.send_started_at,
            Message.delivered_at,
            Message.read_at,
        )
        .join(Contact, Contact.id == Message.contact_id)
        .where(Message.campaign_id == campaign_id, ~Message.is_test)
        .order_by(func.lower(Contact.name).nulls_last(), Contact.phone, Message.id)
    )
    return (await db.execute(query)).all()
