"""Filters and page."""

from uuid import UUID

from shared.database.models.campaign import CampaignStatus
from shared.utils.pagination_util import PageInput
from shared.utils.text_types import SearchText


class ListCampaignsInput(PageInput):
    search: SearchText = ""  # part of the name
    status: CampaignStatus | None = None
    created_by: UUID | None = None  # useful for admins, because staff see only their own
