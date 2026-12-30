"""May this customer get marketing messages?"""

from enum import StrEnum


class ConsentStatus(StrEnum):
    NONE = "none"
    GRANTED = "granted"
    OPTED_OUT = "opted_out"


class ConsentAction(StrEnum):
    GRANTED = "granted"
    OPTED_OUT = "opted_out"
    RESTORED = "restored"
