"""POST /campaigns/{id}/test"""

from uuid import UUID

from fastapi import Request

from modules.campaigns.services.test_campaign_service import send_test
from modules.campaigns.validations.test_campaign_validation import TestCampaignInput
from shared.database.session import Db
from shared.middleware.rate_limit import client_ip
from shared.middleware.require_role import AnyUser


async def test_campaign_controller(
    campaign_id: UUID, body: TestCampaignInput, request: Request, user: AnyUser, db: Db
) -> None:
    await send_test(db, user, campaign_id, body.phone, client_ip(request))
