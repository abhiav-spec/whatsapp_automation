"""The customer list as a CSV file."""

import asyncio

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.contacts.repositories.contact_tags_repository import tags_of
from modules.contacts.repositories.list_contacts_repository import list_all_contacts
from modules.contacts.validations.contact_filters import ContactFilters
from shared.middleware.authenticate import CurrentUser
from shared.utils.csv_util import make_csv
from shared.utils.time_util import indian_time

HEADER = ("name", "phone", "consent", "consent date", "opt-out date", "tags", "added on")


async def export_contacts(
    db: AsyncSession, admin: CurrentUser, filters: ContactFilters, ip: str | None
) -> bytes:
    async with db.begin():
        contacts = await list_all_contacts(db, filters)
        tags = await tags_of(db, [contact.id for contact in contacts])
        write_audit_log(
            db,
            AuditAction.CONTACTS_EXPORTED,
            user_id=admin.id,
            record_type="contact",
            ip_address=ip,
            details={"count": len(contacts)},
        )
    rows = [
        (
            contact.name,
            contact.phone,
            contact.consent_status.value,
            indian_time(contact.consented_at),
            indian_time(contact.opted_out_at),
            "; ".join(tag.name for tag in tags[contact.id]),
            indian_time(contact.created_at),
        )
        for contact in contacts
    ]
    return await asyncio.to_thread(make_csv, HEADER, rows)
