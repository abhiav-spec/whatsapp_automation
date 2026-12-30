"""The customer said STOP. The database also cancels messages that are still waiting."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.consent.services.add_consent_event_service import add_consent_event
from modules.consent.validations.record_opt_out_validation import RecordOptOutInput
from modules.contacts.services.lock_contact_service import lock_contact
from shared.constants.consent import ConsentAction, ConsentStatus
from shared.database.models.contact import Contact
from shared.middleware.authenticate import CurrentUser


async def record_opt_out(
    db: AsyncSession, user: CurrentUser, contact_id: UUID, details: RecordOptOutInput, ip: str | None
) -> Contact:
    """A second STOP changes nothing and is not an error: the customer is already safe."""
    async with db.begin():
        contact = await lock_contact(db, contact_id)
        if contact.consent_status is not ConsentStatus.OPTED_OUT:
            await add_consent_event(db, contact, ConsentAction.OPTED_OUT, details, user, ip)
    return contact
