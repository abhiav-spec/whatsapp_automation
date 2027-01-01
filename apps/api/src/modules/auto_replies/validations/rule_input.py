"""Parts of a rule that create and update share."""

from typing import Annotated, Literal

from pydantic import AfterValidator, Field, StringConstraints

from modules.auto_replies.constants.auto_reply_constants import MAX_KEYWORDS
from shared.utils.simple_text_util import simple_text

Language = Literal["en", "hi"]


def _clean(keyword: str) -> str:
    keyword = simple_text(keyword)
    if not keyword or keyword != keyword.lower():  # the second is a rule of the database
        raise ValueError("needs at least one letter or digit")
    return keyword


def _once(keywords: list[str]) -> list[str]:
    return list(dict.fromkeys(keywords))


Keyword = Annotated[str, StringConstraints(max_length=50), AfterValidator(_clean)]
Keywords = Annotated[list[Keyword], Field(max_length=MAX_KEYWORDS), AfterValidator(_once)]
ReplyText = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=4096, pattern=r"^[^\x00-\x08\x0b\x0c\x0e-\x1f\x7f]*$"
    ),
]
