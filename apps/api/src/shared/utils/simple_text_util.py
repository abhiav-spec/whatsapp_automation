"""Compare what people write. Capitals, spaces, punctuation and emoji do not matter."""

import unicodedata


def simple_text(text: str | None) -> str:
    text = unicodedata.normalize("NFC", unicodedata.normalize("NFKC", text or "").casefold())
    kept = []
    for letter in text:
        kind = unicodedata.category(letter)
        if kind == "Cf" or letter == "\ufe0f":
            continue  # invisible
        kept.append(letter if kind[0] in "LMN" else " ")
    return " ".join("".join(kept).split())


def has_phrase(text: str, phrase: str) -> bool:
    """Whole words only, so "offer" is not in "coffers". Both texts are simple already."""
    return f" {phrase} " in f" {text} "
