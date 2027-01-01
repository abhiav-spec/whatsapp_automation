"""Messages go out, but Meta tells us nothing. Then a STOP does not reach us either."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from modules.alerts.services.raise_alert_service import raise_alert
from modules.messages.services.message_facts_service import has_messages_without_status
from modules.webhooks.constants.webhook_constants import LOOK_BACK, SILENCE_CHECK_EVERY, SILENT_FOR
from modules.webhooks.repositories.receive_webhook_repository import last_received_at
from shared.utils.time_util import now

ALERT = "Meta has sent no news about our messages for 30 minutes. Check the webhook: a STOP would be missed."


async def report_silence_job(session_factory: async_sessionmaker[AsyncSession], *_) -> timedelta:
    async with session_factory() as db, db.begin():
        last = await last_received_at(db)
        is_silent = last is None or last < now() - SILENT_FOR
        if is_silent and await has_messages_without_status(db, now() - LOOK_BACK, now() - SILENT_FOR):
            await raise_alert(db, "webhook_silent", ALERT)
    return SILENCE_CHECK_EVERY
