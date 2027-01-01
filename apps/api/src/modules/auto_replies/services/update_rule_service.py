"""Change an automatic reply, or switch it on or off."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.audit_logs.services.write_audit_log_service import write_audit_log
from modules.auto_replies.repositories.rules_repository import keywords_of, lock_rule, replace_keywords
from modules.auto_replies.services.check_rule_service import check_rule, explain_taken
from modules.auto_replies.validations.update_rule_validation import UpdateRuleInput
from shared.database.models.auto_reply import AutoReplyRule
from shared.errors.app_errors import NotFound
from shared.middleware.authenticate import CurrentUser


async def update_rule(
    db: AsyncSession, user: CurrentUser, rule_id: UUID, change: UpdateRuleInput, ip: str | None
) -> tuple[AutoReplyRule, list[str]]:
    sent = change.model_fields_set
    with explain_taken():
        async with db.begin():
            rule = await lock_rule(db, rule_id)
            if rule is None:
                raise NotFound("This automatic reply does not exist.")
            keywords = change.keywords if "keywords" in sent else await keywords_of(db, rule_id)
            for name in sent - {"keywords"}:
                setattr(rule, name, getattr(change, name))
            check_rule(rule, keywords)
            if "keywords" in sent:
                await replace_keywords(db, rule_id, keywords)
            rule.updated_by = user.id
            await db.flush()
            await db.refresh(rule)
            write_audit_log(
                db,
                AuditAction.AUTO_REPLY_UPDATED,
                user_id=user.id,
                record_type="auto_reply",
                record_id=rule_id,
                ip_address=ip,
                details={"changed": sorted(sent)},
            )
    return rule, keywords
