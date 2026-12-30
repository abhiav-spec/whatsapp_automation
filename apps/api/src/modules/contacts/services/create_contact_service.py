"""Add one customer."""

from collections.abc import Sequence

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.contacts.repositories.contact_tags_repository import add_tags, tags_of
from modules.contacts.repositories.create_contact_repository import add_contact
from modules.contacts.utils.phone_hash_util import hash_phone
from modules.contacts.validations.create_contact_validation import CreateContactInput
from modules.tags.services.check_tags_service import check_tags_exist
from shared.config.settings import Settings
from shared.database.errors import broken_rule
from shared.database.models.contact import Contact, Tag
from shared.errors.app_errors import RuleBroken
from shared.middleware.authenticate import CurrentUser


async def create_contact(
    db: AsyncSession, settings: Settings, user: CurrentUser, details: CreateContactInput, ip: str | None
) -> tuple[Contact, Sequence[Tag]]:
    # The database sets the consent status: none, or opted out if this number is suppressed.
    contact = Contact(
        name=details.name,
        phone=details.phone,
        phone_hash=hash_phone(details.phone, settings.phone_hash_secret.get_secret_value()),
        created_by=user.id,
    )
    try:
        async with db.begin():
            await check_tags_exist(db, details.tag_ids)
            await add_contact(db, contact)
            await add_tags(db, contact.id, details.tag_ids)
            write_audit_log(
                db,
                AuditAction.CONTACT_CREATED,
                user_id=user.id,
                record_type="contact",
                record_id=contact.id,
                ip_address=ip,
            )
            return contact, (await tags_of(db, [contact.id]))[contact.id]
    except IntegrityError as error:
        if broken_rule(error) != "contacts_phone_unique":
            raise
        raise RuleBroken("A customer with this number already exists.", code="contact_exists") from None
