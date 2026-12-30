"""Lists with pages."""

from pydantic import BaseModel


class PageDto[Item](BaseModel):
    items: list[Item]
    total: int  # on all pages together
    page: int
    page_size: int
