"""GET /contacts/{id}"""

from uuid import UUID

from modules.contacts.dto.get_contact_dto import ConsentHistoryDto, ContactDetailsDto
from modules.contacts.services.get_contact_service import get_contact
from shared.database.session import Db
from shared.middleware.require_role import AnyUser


async def get_contact_controller(contact_id: UUID, _user: AnyUser, db: Db) -> ContactDetailsDto:
    found = await get_contact(db, contact_id)
    history = [
        ConsentHistoryDto(
            action=event.action,
            source=event.source,
            proof_note=event.proof_note,
            recorded_by=user_name,
            occurred_at=event.occurred_at,
        )
        for event, user_name in found.history
    ]
    return ContactDetailsDto.of(found.contact, found.tags, consent_history=history)
