"""GET /contacts"""

from typing import Annotated

from fastapi import Query

from modules.contacts.dto.contact_dto import ContactDto
from modules.contacts.services.list_contacts_service import list_contacts
from modules.contacts.validations.list_contacts_validation import ListContactsInput
from shared.database.session import Db
from shared.dto.page_dto import PageDto
from shared.middleware.require_role import AnyUser


async def list_contacts_controller(
    filters: Annotated[ListContactsInput, Query()], _user: AnyUser, db: Db
) -> PageDto[ContactDto]:
    contacts, tags, total = await list_contacts(db, filters)
    items = [ContactDto.of(contact, tags[contact.id]) for contact in contacts]
    return PageDto(items=items, total=total, page=filters.page, page_size=filters.page_size)
