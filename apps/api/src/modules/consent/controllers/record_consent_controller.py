"""POST /contacts/{id}/consent"""

from uuid import UUID

from fastapi import Request

from modules.consent.dto.consent_dto import ConsentDto
from modules.consent.services.record_consent_service import record_consent
from modules.consent.validations.record_consent_validation import RecordConsentInput
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AnyUser


async def record_consent_controller(
    contact_id: UUID, body: RecordConsentInput, request: Request, user: AnyUser, db: Db
) -> ConsentDto:
    return ConsentDto.of(await record_consent(db, user, contact_id, body, client_ip(request)))
