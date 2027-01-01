"""Times, and Meta's errors in simple words."""

from datetime import timedelta

ANSWERS_WITHIN = timedelta(days=7)  # a reply or STOP after this is not counted for the campaign
RECENT_CAMPAIGNS = 5

ERRORS = {
    130403: "The number is blocked",
    130472: "Meta did not deliver it, because of a test that Meta makes",
    131021: "The number is our own",
    131026: "It cannot be delivered to this number",
    131030: "The number is not on the list of test numbers",
    131042: "There is a problem with the payment",
    131049: "Meta held it back, because this customer got many marketing messages",
    131050: "The customer stopped marketing messages in WhatsApp",
    132000: "The variables do not fit the template",
    132001: "The template does not exist",
    132015: "Meta paused the template",
    132016: "Meta switched the template off",
}
