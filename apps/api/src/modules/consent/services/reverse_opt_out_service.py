"""The customer agreed again after a STOP. Only for admins."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.consent.services.add_consent_event_service import add_consent_event
from modules.consent.validations.reverse_opt_out_validation import ReverseOptOutInput
from modules.contacts.services.lock_contact_service import lock_contact
from shared.constants.consent import ConsentAction, ConsentStatus
from shared.database.models.contact import Contact
from shared.errors.app_errors import RuleBroken
from shared.middleware.authenticate import CurrentUser


async def reverse_opt_out(
    db: AsyncSession, admin: CurrentUser, contact_id: UUID, details: ReverseOptOutInput, ip: str | None
) -> Contact:
    async with db.begin():
        contact = await lock_contact(db, contact_id)
        if contact.consent_status is not ConsentStatus.OPTED_OUT:
            raise RuleBroken("This customer has not said STOP.", code="not_opted_out")
        if details.occurred_at and contact.opted_out_at and details.occurred_at < contact.opted_out_at:
            # An old signed form does not cancel a newer STOP.
            raise RuleBroken("The new consent must be later than the STOP.", code="consent_too_old")
        await add_consent_event(db, contact, ConsentAction.RESTORED, details, admin, ip)
    return contact
