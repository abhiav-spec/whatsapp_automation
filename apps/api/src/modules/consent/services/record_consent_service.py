"""The customer agreed to get marketing messages."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.consent.services.add_consent_event_service import add_consent_event
from modules.consent.validations.record_consent_validation import RecordConsentInput
from modules.contacts.services.lock_contact_service import lock_contact
from shared.constants.consent import ConsentAction, ConsentStatus
from shared.database.models.contact import Contact
from shared.errors.app_errors import RuleBroken
from shared.middleware.authenticate import CurrentUser


async def record_consent(
    db: AsyncSession, user: CurrentUser, contact_id: UUID, details: RecordConsentInput, ip: str | None
) -> Contact:
    async with db.begin():
        contact = await lock_contact(db, contact_id)
        if contact.consent_status is ConsentStatus.OPTED_OUT:
            raise RuleBroken("This customer said STOP. Only an admin can undo that.", code="opted_out")
        await add_consent_event(db, contact, ConsentAction.GRANTED, details, user, ip)
    return contact
