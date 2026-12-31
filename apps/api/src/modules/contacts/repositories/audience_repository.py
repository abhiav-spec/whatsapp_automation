"""Find the customers of a campaign."""

from collections.abc import Collection, Sequence
from uuid import UUID

from sqlalchemy import Row, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.constants.consent import ConsentStatus
from shared.database.models.contact import Contact, ContactTag

Person = Row[tuple[UUID, str | None, ConsentStatus]]


async def find_audience(
    db: AsyncSession, tag_ids: Collection[UUID] | None, needs_all_tags: bool, lock_granted: bool
) -> Sequence[Person]:
    query = select(Contact.id, Contact.name, Contact.consent_status).where(Contact.erased_at.is_(None))
    if tag_ids is not None:
        tagged = select(ContactTag.contact_id).where(ContactTag.tag_id.in_(tag_ids))
        if needs_all_tags:
            tagged = tagged.group_by(ContactTag.contact_id).having(func.count() == len(tag_ids))
        query = query.where(Contact.id.in_(tagged))
    if lock_granted:
        # Until the messages are saved, nobody here can say STOP or be erased.
        query = query.where(Contact.consent_status == ConsentStatus.GRANTED).with_for_update(read=True)
    return (await db.execute(query.order_by(Contact.id))).all()
