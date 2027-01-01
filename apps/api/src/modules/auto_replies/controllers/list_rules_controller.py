"""GET /auto-replies"""

from modules.auto_replies.dto.rule_dto import RuleDto
from modules.auto_replies.services.list_rules_service import list_all_rules
from shared.database.session import Db
from shared.middleware.require_role import AdminUser


async def list_rules_controller(_user: AdminUser, db: Db) -> list[RuleDto]:
    return [RuleDto.of(rule, keywords) for rule, keywords in await list_all_rules(db)]
