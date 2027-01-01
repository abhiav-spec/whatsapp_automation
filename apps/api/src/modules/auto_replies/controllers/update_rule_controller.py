"""PATCH /auto-replies/{id}"""

from uuid import UUID

from fastapi import Request

from modules.auto_replies.dto.rule_dto import RuleDto
from modules.auto_replies.services.update_rule_service import update_rule
from modules.auto_replies.validations.update_rule_validation import UpdateRuleInput
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AdminUser


async def update_rule_controller(
    rule_id: UUID, body: UpdateRuleInput, request: Request, user: AdminUser, db: Db
) -> RuleDto:
    return RuleDto.of(*await update_rule(db, user, rule_id, body, client_ip(request)))
