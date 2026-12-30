"""Clean numbers to 91XXXXXXXXXX."""

import re
from typing import Annotated

from pydantic import AfterValidator, StringConstraints

# Characters people put between digits. The last group is invisible and comes from copying a number.
SEPARATORS = re.compile(r"[\s().\-\u2010-\u2015\u200b-\u200f\u202a-\u202e\u2060-\u2069]")
INDIAN_MOBILE = re.compile(r"(?:0|91|910)?([6-9][0-9]{9})")
WITH_COUNTRY_CODE = re.compile(r"(?:\+|00)910?([6-9][0-9]{9})")


def clean_phone(text: str) -> str | None:
    """Return 919876543210 for any usual way to write an Indian mobile number, or None."""
    text = SEPARATORS.sub("", text)
    # After + or 00 comes a country code, so +98 765 432 10 is a number in Iran, not in India.
    pattern = WITH_COUNTRY_CODE if text.startswith(("+", "00")) else INDIAN_MOBILE
    match = pattern.fullmatch(text)
    return f"91{match[1]}" if match else None


def _must_be_a_phone(text: str) -> str:
    phone = clean_phone(text)
    if phone is None:
        raise ValueError("Enter an Indian mobile number with 10 digits.")
    return phone


Phone = Annotated[str, StringConstraints(max_length=40), AfterValidator(_must_be_a_phone)]
