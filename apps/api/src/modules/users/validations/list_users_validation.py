"""Filters for the list."""

from shared.constants.roles import Role
from shared.utils.pagination_util import PageInput
from shared.utils.text_types import SearchText


class ListUsersInput(PageInput):
    search: SearchText = ""  # part of a name or email
    role: Role | None = None
    is_active: bool | None = None
