"""One campaign with its text and the number of messages in each status."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.campaigns.services.find_campaign_service import find_own_campaign
from modules.messages.services.queue_messages_service import count_messages
from modules.templates.dto.list_templates_dto import TemplateDto
from modules.templates.services.get_template_service import get_template
from shared.database.models.campaign import Campaign
from shared.database.models.message import MessageStatus
from shared.middleware.authenticate import CurrentUser


async def get_campaign(
    db: AsyncSession, user: CurrentUser, campaign_id: UUID
) -> tuple[Campaign, TemplateDto, dict[MessageStatus, int]]:
    async with db.begin():
        campaign = await find_own_campaign(db, user, campaign_id)
        template = await get_template(db, campaign.template_id)
        return campaign, template, await count_messages(db, campaign.id)
