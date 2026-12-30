"""Save one consent event and its audit log entry. The caller has locked the customer."""

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.consent.repositories.add_consent_event_repository import add_event
from modules.consent.validations.consent_event_input import ConsentEventInput
from shared.constants.consent import ConsentAction
from shared.database.models.consent import ConsentEvent
from shared.database.models.contact import Contact
from shared.middleware.authenticate import CurrentUser

AUDIT = {
    ConsentAction.GRANTED: AuditAction.CONSENT_GRANTED,
    ConsentAction.OPTED_OUT: AuditAction.CONSENT_OPTED_OUT,
    ConsentAction.RESTORED: AuditAction.CONSENT_RESTORED,
}


async def add_consent_event(
    db: AsyncSession,
    contact: Contact,
    action: ConsentAction,
    details: ConsentEventInput,
    user: CurrentUser,
    ip_address: str | None,
) -> None:
    event = ConsentEvent(
        contact_id=contact.id,
        action=action,
        source=details.source.value,
        proof_note=details.proof_note,
        user_id=user.id,
    )
    if details.occurred_at is not None:
        event.occurred_at = details.occurred_at  # otherwise the database writes the time
    await add_event(db, contact, event)
    write_audit_log(
        db,
        AUDIT[action],
        user_id=user.id,
        record_type="contact",
        record_id=contact.id,
        ip_address=ip_address,
        details={"source": details.source.value},  # not the note, which could hold personal details
    )
