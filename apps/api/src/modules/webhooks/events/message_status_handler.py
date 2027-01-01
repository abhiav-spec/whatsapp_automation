"""Sent, delivered, read, failed."""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from modules.auto_replies.services.save_reply_result_service import update_reply_status
from modules.messages.services.update_status_service import update_status
from modules.webhooks.events.outcome import Outcome
from shared.config.settings import Settings
from shared.whatsapp.payload_reader import read_status


async def handle_status(db: AsyncSession, settings: Settings, item: dict[str, Any]) -> Outcome:
    report = read_status(item)
    if report is None:
        return Outcome()
    is_ours, contact = await update_status(db, settings.whatsapp_phone_number_id, report)
    if not is_ours:
        is_ours, contact = await update_reply_status(db, settings.whatsapp_phone_number_id, report)
    return Outcome(contact_id=contact.id if contact else None, was_erased=is_ours and contact is None)
