"""GET /webhooks/whatsapp"""

from typing import Annotated

from fastapi import Query
from fastapi.responses import PlainTextResponse

from modules.webhooks.services.verify_webhook_service import verify_webhook
from modules.webhooks.validations.verify_webhook_validation import VerifyWebhookInput
from shared.middleware.portal import AppSettings


async def verify_webhook_controller(
    question: Annotated[VerifyWebhookInput, Query()], settings: AppSettings
) -> PlainTextResponse:
    return PlainTextResponse(verify_webhook(settings, question))
