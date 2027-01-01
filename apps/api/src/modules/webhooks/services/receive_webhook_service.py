"""Check the signature and save. The work is done later, so Meta never waits for it."""

import json
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from modules.webhooks.repositories.receive_webhook_repository import add_new_events
from modules.webhooks.utils.clean_json_util import clean_json
from modules.webhooks.utils.event_key_util import event_key
from shared.config.settings import Settings
from shared.errors.app_errors import NotAllowed, NotAvailable
from shared.whatsapp.payload_reader import items_of
from shared.whatsapp.signature import is_from_meta

log = logging.getLogger("webhook")


async def receive_webhook(db: AsyncSession, settings: Settings, body: bytes, signature: str | None) -> None:
    """Returning means "saved". After any error Meta sends the same webhook again, for up to 7 days."""
    if settings.meta_app_secret is None:
        raise NotAvailable(code="webhook_not_set_up")
    if not is_from_meta(body, signature, settings.meta_app_secret.get_secret_value()):
        raise NotAllowed(code="wrong_signature")
    try:
        payload = clean_json(json.loads(body))
    except (ValueError, RecursionError):
        log.error("A webhook with a good signature could not be read.")
        return  # it would look the same the next time
    rows = [
        {"event_key": event_key(name, item), "field": name, "payload": item}
        for name, item in items_of(payload, settings.whatsapp_phone_number_id)
    ]
    if rows:
        async with db.begin():
            await add_new_events(db, rows)
