"""Filters and page."""

from typing import Literal
from uuid import UUID

from shared.database.models.follow_up import FollowUpStatus
from shared.utils.pagination_util import PageInput


class ListFollowUpsInput(PageInput):
    status: FollowUpStatus = FollowUpStatus.OPEN
    # Useful for admins, because staff see only their own. "nobody" shows those an admin must pick up.
    assigned_to: UUID | Literal["nobody"] | None = None
