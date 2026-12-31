"""For uploads: use the tags that exist and create the others. The caller opens the transaction."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.tags.repositories.create_tag_repository import add_missing_tags, find_tags_by_name


async def get_or_create_tags(
    db: AsyncSession, user_id: UUID, names: Sequence[str], ip_address: str | None
) -> dict[str, UUID]:
    """Return the ID for each name. Capital letters make no difference."""
    for tag_id in await add_missing_tags(db, names, user_id):
        write_audit_log(
            db,
            AuditAction.TAG_CREATED,
            user_id=user_id,
            record_type="tag",
            record_id=tag_id,
            ip_address=ip_address,
        )
    return await find_tags_by_name(db, names)
