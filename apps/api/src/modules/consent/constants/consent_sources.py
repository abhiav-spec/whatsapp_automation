"""How a customer agreed or stopped."""

from enum import StrEnum


class ConsentSource(StrEnum):
    """What a person can choose. Automatic replies will add whatsapp_reply by themselves."""

    BILLING_FORM = "billing_form"
    SIGNED_FORM = "signed_form"
    WEBSITE = "website"
    SHOP_VISIT = "shop_visit"
    PHONE_CALL = "phone_call"
    OTHER = "other"  # needs a note
