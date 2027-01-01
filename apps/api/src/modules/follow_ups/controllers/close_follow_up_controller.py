"""POST /follow-ups/{id}/close"""

from uuid import UUID

from fastapi import Request

from modules.follow_ups.services.close_follow_up_service import close_follow_up
from modules.follow_ups.validations.close_follow_up_validation import CloseFollowUpInput
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AnyUser


async def close_follow_up_controller(
    follow_up_id: UUID, body: CloseFollowUpInput, request: Request, user: AnyUser, db: Db
) -> None:
    await close_follow_up(db, user, follow_up_id, body.note, client_ip(request))
