"""One page of customers with their tags."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.contacts.repositories import list_contacts_repository
from modules.contacts.repositories.contact_tags_repository import tags_of
from modules.contacts.validations.list_contacts_validation import ListContactsInput
from shared.database.models.contact import Contact, Tag


async def list_contacts(
    db: AsyncSession, filters: ListContactsInput
) -> tuple[Sequence[Contact], dict[UUID, list[Tag]], int]:
    async with db.begin():
        contacts, total = await list_contacts_repository.list_contacts(db, filters)
        return contacts, await tags_of(db, [contact.id for contact in contacts]), total
