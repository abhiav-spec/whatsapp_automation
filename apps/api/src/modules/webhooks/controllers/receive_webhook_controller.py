"""POST /webhooks/whatsapp"""

from typing import Annotated

from fastapi import Header, Request, Response

from modules.webhooks.constants.webhook_constants import MAX_BODY
from modules.webhooks.services.receive_webhook_service import receive_webhook
from shared.database.session import Db
from shared.errors.app_errors import FileTooLarge
from shared.middleware.portal import AppSettings


async def receive_webhook_controller(
    request: Request,
    db: Db,
    settings: AppSettings,
    x_hub_signature_256: Annotated[str | None, Header()] = None,
) -> Response:
    await receive_webhook(db, settings, await _read_body(request), x_hub_signature_256)
    return Response()


async def _read_body(request: Request) -> bytes:
    """Anybody can send something here, so a huge body is not read to its end."""
    body = bytearray()
    async for part in request.stream():
        body += part
        if len(body) > MAX_BODY:
            raise FileTooLarge("The request is too large.", code="too_large")
    return bytes(body)
