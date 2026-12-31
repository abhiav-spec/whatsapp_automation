"""Look at everything once more, just before a message is sent."""

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from modules.campaigns.services.sending_campaign_service import get_sending_campaign, pause_for_problem
from modules.contacts.services.audience_service import lock_for_message
from modules.messages.constants.message_constants import TEMPLATE_CHANGED, TEMPLATE_PROBLEM
from modules.messages.repositories.message_repository import contact_of, lock_message
from modules.messages.services.weekly_limit_service import is_at_weekly_limit
from modules.templates.dto.list_templates_dto import TemplateDto
from modules.templates.services.get_template_service import get_template
from modules.whatsapp_account.services.get_daily_limit_service import is_sending_paused
from shared.config.settings import Settings
from shared.constants.consent import ConsentStatus
from shared.database.models.campaign import Campaign, CampaignStatus
from shared.database.models.message import Message, MessageStatus
from shared.utils.time_util import now
from shared.whatsapp.payload_builder import template_message


@dataclass(frozen=True)
class Ready:
    payload: dict[str, Any]


async def prepare_message(db: AsyncSession, settings: Settings, message_id: UUID) -> Ready | None:
    """Change the message to sending and return what to send, or None if it must not be sent now.

    The customer is locked first and the message second, as everywhere else. This also makes two
    messages to one customer wait for each other, so that the limit for 7 days holds.
    """
    contact_id = await contact_of(db, message_id)
    contact = await lock_for_message(db, contact_id) if contact_id else None
    message = await lock_message(db, message_id)
    if message is None or message.status is not MessageStatus.QUEUED:
        return None  # delivered twice by RabbitMQ, or cancelled meanwhile
    if contact is None or contact.consent_status is not ConsentStatus.GRANTED:
        return _skip(message, "opted_out" if contact else "contact_erased")
    if await is_sending_paused(db, settings.whatsapp_phone_number_id):
        return _wait(message)

    campaign = await get_sending_campaign(db, message.campaign_id, lock=not message.is_test)
    if campaign.status is CampaignStatus.CANCELLED:
        return _skip(message, "campaign_cancelled")
    if not message.is_test:
        if campaign.status is not CampaignStatus.SENDING:
            return _wait(message)
        limit = settings.max_marketing_per_7_days
        if await is_at_weekly_limit(db, message.contact_id, now(), limit):
            return _skip(message, "weekly_limit")

    template = await get_template(db, campaign.template_id)
    if problem := _template_problem(template, campaign, message):
        if message.is_test:
            return _skip(message, problem)
        await pause_for_problem(db, campaign, problem)
        return _wait(message)

    message.status = MessageStatus.SENDING
    return Ready(
        template_message(
            message.id,
            contact.phone,
            template.name,
            template.language,
            template.variables,
            message.variables,
        )
    )


def _template_problem(template: TemplateDto, campaign: Campaign, message: Message) -> str | None:
    if not template.can_use:
        return TEMPLATE_PROBLEM
    changed = campaign.body_snapshot is not None and campaign.body_snapshot != template.body
    if changed or not message.variables.keys() >= set(template.variables):
        return TEMPLATE_CHANGED  # customers would get another text than the one that was confirmed
    return None


def _skip(message: Message, reason: str) -> None:
    message.status, message.skip_reason = MessageStatus.SKIPPED, reason


def _wait(message: Message) -> None:
    message.published_at = None  # the dispatcher gives it out again when sending goes on
