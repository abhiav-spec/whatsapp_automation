"""POST /auto-replies"""

from fastapi import Request

from modules.auto_replies.dto.rule_dto import RuleDto
from modules.auto_replies.services.create_rule_service import create_rule
from modules.auto_replies.validations.create_rule_validation import CreateRuleInput
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AdminUser


async def create_rule_controller(body: CreateRuleInput, request: Request, user: AdminUser, db: Db) -> RuleDto:
    return RuleDto.of(await create_rule(db, user.id, body, client_ip(request)), body.keywords)
