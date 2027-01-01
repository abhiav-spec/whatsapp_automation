"""Is this message a STOP?"""

from shared.utils.simple_text_util import has_phrase, simple_text

# The whole message must be one of these.
STOP_WORDS = {
    "stop",
    "stopall",
    "stop all",
    "stop it",
    "stop this",
    "stop now",
    "stop please",
    "please stop",
    "stop promotions",
    "stop offer",
    "stop offers",
    "stop message",
    "stop messages",
    "stop sms",
    "stop sending",
    "stop sending offers",
    "stop sending messages",
    "stop sending me messages",
    "no more offers",
    "no more messages",
    "dont message me",
    "don t message me",
    "do not message me",
    "unsubscribe",
    "unsubscribe me",
    "unsubscribe from promos",
    "unsubscribe from all",
    "opt out",
    "optout",
    "बंद करो",
    "बंद करें",
    "बंद कर दो",
    "मैसेज बंद करो",
    "मैसेज मत भेजो",
    "रोको",
    "स्टॉप",
    "band karo",
    "band kar do",
    "message band karo",
    "message mat bhejo",
}
# Somewhere in a longer message, these can mean a STOP. Only a person can tell.
MAYBE = (
    "stop",
    "unsubscribe",
    "opt out",
    "optout",
    "बंद कर",
    "बंद करो",
    "बंद करें",
    "रोको",
    "स्टॉप",
    "band karo",
    "band kar do",
    "mat bhejo",
)


def is_stop(text: str | None) -> bool:
    return simple_text(text) in STOP_WORDS


def may_be_stop(text: str | None) -> bool:
    simple = simple_text(text)
    return any(has_phrase(simple, phrase) for phrase in MAYBE)
