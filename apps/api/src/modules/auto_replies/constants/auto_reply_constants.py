"""Limits, times and lists of words."""

from datetime import timedelta

MAX_REPLIES_PER_HOUR = 5  # for one customer, so that two robots cannot talk for ever
REPLY_WITHIN = timedelta(hours=23, minutes=50)  # Meta allows 24 hours
MENU_ONCE_IN = timedelta(hours=24)

WAIT_BEFORE_RETRY = (1, 5)  # seconds
STUCK_AFTER = timedelta(minutes=5)  # much longer than all tries together
CHECK_EVERY = timedelta(minutes=1)

MAX_KEYWORDS = 20
WORDS_IN_A_SHORT_MESSAGE = 5  # a keyword counts inside a message only if the message is this short

# Messages that a person wrote to us. Reactions, stickers and news from WhatsApp itself need no answer.
ANSWERED_KINDS = {
    "text",
    "button",
    "interactive",
    "image",
    "audio",
    "video",
    "document",
    "location",
    "contacts",
    "order",
}
# "No offer please" is not a wish for an offer.
NO_WORDS = {"no", "not", "dont", "don", "never", "nahi", "nahin", "mat", "नहीं", "मत"}
# The end of a talk. A menu after "thanks" would be annoying.
SMALL_TALK = {
    "ok",
    "okay",
    "ok thanks",
    "ok thank you",
    "thanks",
    "thank you",
    "thank you so much",
    "theek hai",
    "thik hai",
    "dhanyavad",
    "shukriya",
    "ठीक है",
    "धन्यवाद",
    "शुक्रिया",
}
