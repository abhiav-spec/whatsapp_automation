"""Add an automatic reply."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.auto_replies.repositories.rules_repository import replace_keywords
from modules.auto_replies.services.check_rule_service import check_rule, explain_taken
from modules.auto_replies.validations.create_rule_validation import CreateRuleInput
from shared.database.models.auto_reply import AutoReplyRule


async def create_rule(
    db: AsyncSession, user_id: UUID | None, details: CreateRuleInput, ip: str | None
) -> AutoReplyRule:
    """user_id is None when it comes from the server's terminal."""
    rule = AutoReplyRule(**details.model_dump(exclude={"keywords"}), updated_by=user_id)
    check_rule(rule, details.keywords)
    with explain_taken():
        async with db.begin():
            db.add(rule)
            await db.flush()
            await replace_keywords(db, rule.id, details.keywords)
            write_audit_log(
                db,
                AuditAction.AUTO_REPLY_CREATED,
                user_id=user_id,
                record_type="auto_reply",
                record_id=rule.id,
                ip_address=ip,
            )
    return rule
