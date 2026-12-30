"""Change the name or the tags."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.contacts.repositories.contact_tags_repository import add_tags, remove_tags, tags_of
from modules.contacts.repositories.get_contact_repository import find_contact
from modules.contacts.services.get_contact_service import ContactNotFound
from modules.contacts.validations.update_contact_validation import UpdateContactInput
from modules.tags.services.check_tags_service import check_tags_exist
from shared.database.models.contact import Contact, Tag
from shared.middleware.authenticate import CurrentUser


async def update_contact(
    db: AsyncSession, user: CurrentUser, contact_id: UUID, change: UpdateContactInput, ip: str | None
) -> tuple[Contact, Sequence[Tag]]:
    async with db.begin():
        contact = await find_contact(db, contact_id, lock=True)
        if contact is None:
            raise ContactNotFound
        changed = []
        if "name" in change.model_fields_set and change.name != contact.name:
            contact.name = change.name
            changed.append("name")
        if "tag_ids" in change.model_fields_set:
            current = {tag.id for tag in (await tags_of(db, [contact.id]))[contact.id]}
            if change.tag_ids != current:
                await check_tags_exist(db, change.tag_ids)
                await remove_tags(db, contact.id, current - change.tag_ids)
                await add_tags(db, contact.id, change.tag_ids - current)
                changed.append("tags")
        if changed:
            write_audit_log(
                db,
                AuditAction.CONTACT_UPDATED,
                user_id=user.id,
                record_type="contact",
                record_id=contact.id,
                ip_address=ip,
                details={"changed": changed},  # what changed, not the values
            )
        return contact, (await tags_of(db, [contact.id]))[contact.id]
