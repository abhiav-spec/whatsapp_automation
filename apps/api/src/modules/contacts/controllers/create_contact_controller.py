"""POST /contacts"""

from fastapi import Request

from modules.contacts.dto.contact_dto import ContactDto
from modules.contacts.services.create_contact_service import create_contact
from modules.contacts.validations.create_contact_validation import CreateContactInput
from shared.database.session import Db
from shared.middleware.portal import AppSettings
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AnyUser


async def create_contact_controller(
    body: CreateContactInput, request: Request, user: AnyUser, settings: AppSettings, db: Db
) -> ContactDto:
    return ContactDto.of(*await create_contact(db, settings, user, body, client_ip(request)))
