"""What Meta's error codes mean for us.

https://developers.facebook.com/documentation/business-messaging/whatsapp/support/error-codes
The codes that concern one message come with the campaigns module.
"""

from enum import StrEnum


class PauseReason(StrEnum):
    TOKEN_EXPIRED = "token_expired"  # noqa: S105 - a name, not a token
    PAYMENT_PROBLEM = "payment_problem"
    ACCOUNT_RESTRICTED = "account_restricted"
    NUMBER_RESTRICTED = "number_restricted"


# With these errors every other message would fail too.
_PAUSE_ALL = {
    0: PauseReason.TOKEN_EXPIRED,
    190: PauseReason.TOKEN_EXPIRED,
    368: PauseReason.ACCOUNT_RESTRICTED,
    131031: PauseReason.ACCOUNT_RESTRICTED,
    131042: PauseReason.PAYMENT_PROBLEM,
    131048: PauseReason.NUMBER_RESTRICTED,
}


def pause_reason(code: int | None) -> PauseReason | None:
    """Why all sending must stop after this error, or None if it may go on."""
    return None if code is None else _PAUSE_ALL.get(code)
