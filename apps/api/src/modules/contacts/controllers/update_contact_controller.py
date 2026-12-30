"""PATCH /contacts/{id}"""

from uuid import UUID

from fastapi import Request

from modules.contacts.dto.contact_dto import ContactDto
from modules.contacts.services.update_contact_service import update_contact
from modules.contacts.validations.update_contact_validation import UpdateContactInput
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AnyUser


async def update_contact_controller(
    contact_id: UUID, body: UpdateContactInput, request: Request, user: AnyUser, db: Db
) -> ContactDto:
    return ContactDto.of(*await update_contact(db, user, contact_id, body, client_ip(request)))
