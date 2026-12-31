"""For uploads: add new customers and complete the saved ones. The caller opens the transaction."""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.contacts.repositories.save_many_contacts_repository import (
    add_new_contacts,
    add_tag_links,
    fill_names,
    lock_contacts_by_phone,
)
from modules.contacts.utils.phone_hash_util import hash_phone
from shared.config.settings import Settings
from shared.database.models.contact import Contact


@dataclass(frozen=True)
class NewContact:
    phone: str
    name: str | None
    tag_ids: set[UUID]


@dataclass(frozen=True)
class SavedContacts:
    contacts: dict[str, Contact]  # by phone
    added: int


async def save_many_contacts(
    db: AsyncSession, settings: Settings, user_id: UUID, people: Sequence[NewContact]
) -> SavedContacts:
    """A saved name is never replaced, and tags are only added."""
    secret = settings.phone_hash_secret.get_secret_value()
    rows = [
        {"name": p.name, "phone": p.phone, "phone_hash": hash_phone(p.phone, secret), "created_by": user_id}
        for p in people
    ]
    added = await add_new_contacts(db, rows)
    contacts = await lock_contacts_by_phone(db, [p.phone for p in people])
    if len(contacts) != len(people):
        raise RuntimeError("A customer was erased during the upload")
    await fill_names(
        db,
        [
            {"contact_id": contacts[p.phone].id, "new_name": p.name}
            for p in people
            if p.name and contacts[p.phone].name is None
        ],
    )
    await add_tag_links(db, [(contacts[p.phone].id, tag_id) for p in people for tag_id in p.tag_ids])
    return SavedContacts(contacts, added)
