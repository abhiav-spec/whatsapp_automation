"""Show what a draft would do. It changes nothing."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.campaigns.dto.campaign_dto import CampaignDto
from modules.campaigns.dto.preview_campaign_dto import BlockedDto, PreviewDto, SampleDto
from modules.campaigns.services.find_campaign_service import lock_campaign
from modules.campaigns.utils.audience_util import find_customers
from modules.campaigns.utils.cost_util import estimate_cost
from modules.campaigns.utils.message_values_util import missing_variables, values_for
from modules.messages.services.weekly_limit_service import contacts_at_weekly_limit
from modules.templates.services.get_template_service import get_template
from modules.templates.utils.template_variables_util import fill_variables
from modules.whatsapp_account.services.get_daily_limit_service import get_daily_limit
from shared.config.settings import Settings
from shared.constants.consent import ConsentStatus
from shared.database.models.campaign import CampaignStatus
from shared.middleware.authenticate import CurrentUser
from shared.utils.time_util import now


async def preview_campaign(
    db: AsyncSession, user: CurrentUser, settings: Settings, campaign_id: UUID
) -> PreviewDto:
    async with db.begin():
        draft = CampaignDto.of(await lock_campaign(db, user, campaign_id, CampaignStatus.DRAFT))
        template = await get_template(db, draft.template_id)
        customers = await find_customers(db, draft.audience)
        at_limit = await contacts_at_weekly_limit(db, now(), settings.max_marketing_per_7_days)
        daily_limit = await get_daily_limit(db, settings.whatsapp_phone_number_id)

    granted = [person for person in customers if person.consent_status is ConsentStatus.GRANTED]
    eligible = [person for person in granted if person.id not in at_limit]
    missing = missing_variables(template.variables, draft.variables)
    checks = {
        "template_problem": not template.can_use,
        "missing_variables": bool(missing),
        "no_audience": draft.audience.is_empty,
        "no_customers": not draft.audience.is_empty and not eligible,
    }
    problems = [name for name, is_wrong in checks.items() if is_wrong]
    values = values_for(template.variables, draft.variables, eligible[0].name if eligible else None)
    return PreviewDto(
        can_confirm=not problems,
        problems=problems,
        missing_variables=missing,
        customers=len(customers),
        eligible=len(eligible),
        blocked=BlockedDto(
            no_consent=sum(person.consent_status is ConsentStatus.NONE for person in customers),
            opted_out=sum(person.consent_status is ConsentStatus.OPTED_OUT for person in customers),
            weekly_limit=len(granted) - len(eligible),
        ),
        sample=SampleDto(
            header=template.header,
            body=fill_variables(template.body, values),
            footer=template.footer,
            buttons=template.buttons,
        ),
        estimated_cost=estimate_cost(len(eligible), settings.marketing_rate_inr),
        days_needed=-(-len(eligible) // daily_limit) if daily_limit else min(len(eligible), 1),
    )
