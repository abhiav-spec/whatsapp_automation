"""Is the whole message only a STOP?"""

import unicodedata

STOP_WORDS = {
    "stop",
    "stop all",
    "stopall",
    "stop promotions",
    "stop messages",
    "unsubscribe",
    "unsubscribe from promos",
    "unsubscribe from all",
    "opt out",
    "optout",
    "बंद करो",
    "बंद करें",
    "बंद कर दो",
    "रोको",
    "स्टॉप",
    "band karo",
    "band kar do",
}


def is_stop(text: str | None) -> bool:
    """Capitals, spaces, punctuation and emoji do not matter. "Please don't stop" is not a STOP."""
    return _simple(text or "") in STOP_WORDS


def _simple(text: str) -> str:
    text = unicodedata.normalize("NFC", unicodedata.normalize("NFKC", text).casefold())
    kept = []
    for letter in text:
        kind = unicodedata.category(letter)
        if kind == "Cf" or letter == "\ufe0f":
            continue  # invisible
        kept.append(letter if kind[0] in "LMN" else " ")
    return " ".join("".join(kept).split())
