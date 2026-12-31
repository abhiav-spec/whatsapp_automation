"""Fix the audience and the text, and queue one message for each customer.

Everything is saved together or not at all.
"""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.audit_logs.constants.audit_actions import AuditAction
from modules.campaigns.dto.campaign_dto import CampaignDto
from modules.campaigns.services.campaign_log_service import log_campaign
from modules.campaigns.services.check_campaign_service import get_usable_template
from modules.campaigns.services.find_campaign_service import lock_campaign
from modules.campaigns.services.start_campaign_service import start_or_schedule
from modules.campaigns.utils.audience_util import find_customers
from modules.campaigns.utils.cost_util import estimate_cost
from modules.campaigns.utils.message_values_util import missing_variables, values_for
from modules.campaigns.validations.confirm_campaign_validation import ConfirmCampaignInput
from modules.messages.services.queue_messages_service import queue_messages
from modules.messages.services.weekly_limit_service import contacts_at_weekly_limit
from shared.config.settings import Settings
from shared.constants.roles import Role
from shared.database.models.campaign import Campaign, CampaignStatus
from shared.errors.app_errors import RuleBroken
from shared.middleware.authenticate import CurrentUser
from shared.utils.time_util import now


async def confirm_campaign(
    db: AsyncSession,
    user: CurrentUser,
    settings: Settings,
    campaign_id: UUID,
    when: ConfirmCampaignInput,
    ip: str | None,
) -> Campaign:
    async with db.begin():
        campaign = await lock_campaign(db, user, campaign_id, CampaignStatus.DRAFT)
        draft = CampaignDto.of(campaign)
        template = await get_usable_template(db, draft.template_id)
        if missing := missing_variables(template.variables, draft.variables):
            raise RuleBroken(f"Fill in these variables: {', '.join(missing)}.", code="missing_variables")
        if draft.audience.is_empty:
            raise RuleBroken("Choose the customers first.", code="no_audience")

        moment = when.scheduled_at or now()
        at_limit = await contacts_at_weekly_limit(db, moment, settings.max_marketing_per_7_days)
        people = await find_customers(db, draft.audience, lock_granted=True)
        eligible = [person for person in people if person.id not in at_limit]
        if not eligible:
            raise RuleBroken("No customer can get this message now.", code="no_customers")
        await queue_messages(
            db,
            campaign.id,
            (
                (person.id, values_for(template.variables, draft.variables, person.name))
                for person in eligible
            ),
        )

        campaign.confirmed_at = now()
        campaign.body_snapshot = template.body
        campaign.scheduled_at = when.scheduled_at
        campaign.estimated_cost = estimate_cost(len(eligible), settings.marketing_rate_inr)
        campaign.requires_approval = settings.require_admin_approval
        if campaign.requires_approval and user.role is not Role.ADMIN:
            campaign.status = CampaignStatus.PENDING_APPROVAL
        else:
            if campaign.requires_approval:  # an admin who confirms also approves
                campaign.approved_by, campaign.approved_at = user.id, now()
            start_or_schedule(campaign)
        details = {"messages": len(eligible), "status": campaign.status.value}
        log_campaign(db, AuditAction.CAMPAIGN_CONFIRMED, user, campaign, ip, details)
    return campaign
