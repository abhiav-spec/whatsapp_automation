"""Why a customer needs a person."""

from enum import StrEnum


class FollowUpReason(StrEnum):
    ASKED_FOR_PERSON = "asked_for_person"
    MAY_BE_STOP = "may_be_stop"  # STOP inside a longer message
    NO_MATCH = "no_match"  # no keyword, and the menu did not help
    TOO_MANY_MESSAGES = "too_many_messages"  # more than the automatic replies may answer in an hour
    TOO_LATE = "too_late"  # Meta allows no automatic reply after 24 hours
    REPLY_FAILED = "reply_failed"
