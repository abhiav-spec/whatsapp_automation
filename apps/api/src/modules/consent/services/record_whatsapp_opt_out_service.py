"""Meta says that the customer stopped our marketing messages. The caller has locked the customer."""

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.consent.repositories.add_consent_event_repository import add_event
from shared.constants.consent import ConsentAction, ConsentStatus
from shared.database.models.consent import ConsentEvent
from shared.database.models.contact import Contact

SOURCE = "whatsapp"


async def record_whatsapp_opt_out(db: AsyncSession, contact: Contact) -> None:
    if contact.consent_status is ConsentStatus.OPTED_OUT:
        return
    await add_event(
        db, contact, ConsentEvent(contact_id=contact.id, action=ConsentAction.OPTED_OUT, source=SOURCE)
    )
    write_audit_log(
        db,
        AuditAction.CONSENT_OPTED_OUT,
        user_id=None,
        record_type="contact",
        record_id=contact.id,
        details={"source": SOURCE},
    )
