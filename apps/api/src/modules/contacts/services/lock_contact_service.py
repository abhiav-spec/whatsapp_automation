"""Stop other changes to one customer until the transaction ends. Other modules use it too."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.contacts.repositories.get_contact_repository import find_contact
from shared.database.models.contact import Contact
from shared.errors.app_errors import NotFound


class ContactNotFound(NotFound):
    message = "This customer does not exist or was erased."


async def lock_contact(db: AsyncSession, contact_id: UUID) -> Contact:
    contact = await find_contact(db, contact_id, lock=True)
    if contact is None:
        raise ContactNotFound
    return contact
