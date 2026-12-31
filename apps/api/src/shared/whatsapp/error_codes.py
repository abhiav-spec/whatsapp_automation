"""What Meta's error codes mean for us.

https://developers.facebook.com/documentation/business-messaging/whatsapp/support/error-codes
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


class SendProblem(StrEnum):
    """What to do after Meta refused one message."""

    STOP_ALL = "stop_all"  # the message waits, see pause_reason
    PAUSE_CAMPAIGN = "pause_campaign"  # the message waits, its template cannot be used
    TRY_LATER = "try_later"
    OPTED_OUT = "opted_out"
    THIS_CUSTOMER = "this_customer"  # the others can still get it
    NOT_KNOWN = "not_known"


# How often to try: more for "too fast", less for a fault at Meta.
RETRIES = {4: 5, 80007: 5, 130429: 5, 131056: 5, 2: 3, 131000: 3, 131016: 3}
_TEMPLATE = {132000, 132001, 132007, 132015, 132016}
_CUSTOMER = {130403, 130472, 131021, 131026, 131030, 131047, 131049, 132005, 132012}


def send_problem(code: int | None) -> SendProblem:
    if pause_reason(code):
        return SendProblem.STOP_ALL
    if code in _TEMPLATE:
        return SendProblem.PAUSE_CAMPAIGN
    if code in RETRIES:
        return SendProblem.TRY_LATER
    if code == 131050:
        return SendProblem.OPTED_OUT
    return SendProblem.THIS_CUSTOMER if code in _CUSTOMER else SendProblem.NOT_KNOWN
