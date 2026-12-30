"""Create a tag. VIP and vip are the same tag."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.tags.repositories.create_tag_repository import add_tag
from shared.database.errors import broken_rule
from shared.database.models.contact import Tag
from shared.errors.app_errors import RuleBroken
from shared.middleware.authenticate import CurrentUser


async def create_tag(db: AsyncSession, user: CurrentUser, name: str, ip_address: str | None) -> Tag:
    tag = Tag(name=name, created_by=user.id)
    try:
        async with db.begin():
            await add_tag(db, tag)
            write_audit_log(
                db,
                AuditAction.TAG_CREATED,
                user_id=user.id,
                record_type="tag",
                record_id=tag.id,
                ip_address=ip_address,
            )
    except IntegrityError as error:
        if broken_rule(error) != "tags_name_unique":
            raise
        raise RuleBroken("This tag already exists.", code="tag_exists") from None
    return tag
