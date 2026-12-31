"""Filters and page."""

from shared.utils.pagination_util import PageInput
from shared.utils.text_types import SearchText


class ListTemplatesInput(PageInput):
    search: SearchText = ""  # part of the name or text
    include_unapproved: bool = False
