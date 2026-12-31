"""Times and texts of this module."""

from datetime import timedelta

from shared.whatsapp.error_codes import PauseReason

CHECK_EVERY = timedelta(hours=1)
RETRY_AFTER = timedelta(minutes=5)  # after a check that got no answer
OLD_AFTER = timedelta(hours=2)  # the hourly check has probably stopped

NO_ANSWER = "no_answer"
REFUSED = "refused"

PAUSE_MESSAGES = {
    PauseReason.TOKEN_EXPIRED: "All sending stopped: the WhatsApp access token no longer works.",
    PauseReason.PAYMENT_PROBLEM: "All sending stopped: Meta reports a payment problem.",
    PauseReason.ACCOUNT_RESTRICTED: "All sending stopped: Meta restricted the WhatsApp account.",
    PauseReason.NUMBER_RESTRICTED: "All sending stopped: Meta restricted the phone number.",
}
