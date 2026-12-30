"""POST /contacts/{id}/opt-out"""

from uuid import UUID

from fastapi import Request

from modules.consent.dto.consent_dto import ConsentDto
from modules.consent.services.record_opt_out_service import record_opt_out
from modules.consent.validations.record_opt_out_validation import RecordOptOutInput
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AnyUser


async def record_opt_out_controller(
    contact_id: UUID, body: RecordOptOutInput, request: Request, user: AnyUser, db: Db
) -> ConsentDto:
    return ConsentDto.of(await record_opt_out(db, user, contact_id, body, client_ip(request)))
