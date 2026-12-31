"""Queue one test message, before the campaign goes to customers."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.campaigns.constants.campaign_constants import MAX_TESTS
from modules.campaigns.dto.campaign_dto import CampaignDto
from modules.campaigns.services.campaign_log_service import log_campaign
from modules.campaigns.services.check_campaign_service import get_usable_template
from modules.campaigns.services.find_campaign_service import lock_campaign
from modules.campaigns.utils.message_values_util import missing_variables, values_for
from modules.contacts.services.audience_service import lock_by_phone
from modules.messages.services.queue_messages_service import count_test_messages, queue_messages
from shared.constants.consent import ConsentStatus
from shared.database.models.campaign import CampaignStatus
from shared.errors.app_errors import RuleBroken
from shared.middleware.authenticate import CurrentUser


async def send_test(
    db: AsyncSession, user: CurrentUser, campaign_id: UUID, phone: str, ip: str | None
) -> None:
    async with db.begin():
        campaign = await lock_campaign(
            db,
            user,
            campaign_id,
            CampaignStatus.DRAFT,
            CampaignStatus.PENDING_APPROVAL,
            CampaignStatus.SCHEDULED,
        )
        draft = CampaignDto.of(campaign)
        template = await get_usable_template(db, draft.template_id)
        if missing := missing_variables(template.variables, draft.variables):
            raise RuleBroken(f"Fill in these variables: {', '.join(missing)}.", code="missing_variables")
        if await count_test_messages(db, campaign.id) >= MAX_TESTS:
            raise RuleBroken(f"A campaign can have {MAX_TESTS} test messages.", code="too_many_tests")
        contact = await lock_by_phone(db, phone)
        if contact is None or contact.consent_status is not ConsentStatus.GRANTED:
            raise RuleBroken("Add this number as a customer with consent first.", code="no_consent")
        values = values_for(template.variables, draft.variables, contact.name)
        await queue_messages(db, campaign.id, [(contact.id, values)], is_test=True)
        log_campaign(db, AuditAction.CAMPAIGN_TESTED, user, campaign, ip)
