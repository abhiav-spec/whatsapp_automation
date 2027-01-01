"""The customer stopped our marketing messages on WhatsApp. The caller has locked the customer."""

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.consent.repositories.add_consent_event_repository import add_event
from shared.constants.consent import ConsentAction, ConsentStatus
from shared.database.models.consent import ConsentEvent
from shared.database.models.contact import Contact

FROM_META = "whatsapp"  # Meta told us, by an error or the setting inside WhatsApp
FROM_REPLY = "whatsapp_reply"  # the customer wrote STOP


async def record_whatsapp_opt_out(
    db: AsyncSession, contact: Contact, source: str = FROM_META, stopped_at: datetime | None = None
) -> None:
    if contact.consent_status is ConsentStatus.OPTED_OUT:
        return
    event = ConsentEvent(contact_id=contact.id, action=ConsentAction.OPTED_OUT, source=source)
    if stopped_at is not None:
        event.occurred_at = stopped_at
    await add_event(db, contact, event)
    write_audit_log(
        db,
        AuditAction.CONSENT_OPTED_OUT,
        user_id=None,
        record_type="contact",
        record_id=contact.id,
        details={"source": source},
    )
