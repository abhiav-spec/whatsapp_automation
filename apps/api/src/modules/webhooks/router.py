"""Addresses of this module. Only Meta uses them. Its token or signature takes the place of a login."""

from fastapi import APIRouter, Depends

from modules.webhooks.controllers.receive_webhook_controller import receive_webhook_controller
from modules.webhooks.controllers.verify_webhook_controller import verify_webhook_controller
from shared.middleware.rate_limit import limit_by_address
from shared.middleware.require_role import public

router = APIRouter(prefix="/webhooks/whatsapp", tags=["webhooks"], dependencies=[Depends(public)])

# Only the setup check has a limit. Meta sends many statuses at once from a few addresses.
setup_limit = Depends(limit_by_address("verify-webhook", limit=20, seconds=60))

router.get("", dependencies=[setup_limit])(verify_webhook_controller)
router.post("")(receive_webhook_controller)
