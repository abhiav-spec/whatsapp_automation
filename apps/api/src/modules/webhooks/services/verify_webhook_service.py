"""Answer Meta's setup check only if it knows our token."""

import hmac

from modules.webhooks.validations.verify_webhook_validation import VerifyWebhookInput
from shared.config.settings import Settings
from shared.errors.app_errors import NotAllowed, NotAvailable


def verify_webhook(settings: Settings, question: VerifyWebhookInput) -> str:
    if settings.webhook_verify_token is None:
        raise NotAvailable(code="webhook_not_set_up")
    token = settings.webhook_verify_token.get_secret_value()
    if not hmac.compare_digest(token.encode(), question.token.encode(errors="replace")):
        raise NotAllowed(code="wrong_token")
    return question.challenge
