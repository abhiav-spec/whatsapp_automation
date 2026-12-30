"""POST /contacts/{id}/reverse-opt-out"""

from uuid import UUID

from fastapi import Request

from modules.consent.dto.consent_dto import ConsentDto
from modules.consent.services.reverse_opt_out_service import reverse_opt_out
from modules.consent.validations.reverse_opt_out_validation import ReverseOptOutInput
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AdminUser


async def reverse_opt_out_controller(
    contact_id: UUID, body: ReverseOptOutInput, request: Request, admin: AdminUser, db: Db
) -> ConsentDto:
    return ConsentDto.of(await reverse_opt_out(db, admin, contact_id, body, client_ip(request)))
