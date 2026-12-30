"""Search customers."""

import re
from collections.abc import Sequence

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from modules.contacts.validations.contact_filters import ContactFilters
from modules.contacts.validations.list_contacts_validation import ListContactsInput
from shared.database.models.contact import Contact, ContactTag


def _rules(filters: ContactFilters) -> list[ColumnElement[bool]]:
    rules: list[ColumnElement[bool]] = [Contact.erased_at.is_(None)]
    if filters.search:
        # autoescape: % and _ are searched as plain characters
        matches = [Contact.name.icontains(filters.search, autoescape=True)]
        if re.fullmatch(r"[0-9 ()+.-]+", filters.search):
            digits = re.sub(r"[^0-9]", "", filters.search).lstrip("0")
            if digits:
                matches.append(Contact.phone.contains(digits))
        rules.append(or_(*matches))
    if filters.tag_id is not None:
        rules.append(Contact.id.in_(select(ContactTag.contact_id).where(ContactTag.tag_id == filters.tag_id)))
    if filters.consent_status is not None:
        rules.append(Contact.consent_status == filters.consent_status)
    return rules


NEWEST_FIRST = (Contact.created_at.desc(), Contact.id)


async def list_contacts(db: AsyncSession, filters: ListContactsInput) -> tuple[Sequence[Contact], int]:
    rules = _rules(filters)
    total = await db.scalar(select(func.count()).select_from(Contact).where(*rules)) or 0
    query = select(Contact).where(*rules).order_by(*NEWEST_FIRST)
    return (await db.scalars(query.offset(filters.offset).limit(filters.page_size))).all(), total


async def list_all_contacts(db: AsyncSession, filters: ContactFilters) -> Sequence[Contact]:
    return (await db.scalars(select(Contact).where(*_rules(filters)).order_by(*NEWEST_FIRST))).all()
