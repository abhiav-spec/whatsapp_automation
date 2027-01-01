"""Filter and page."""

from shared.utils.pagination_util import PageInput


class ListAlertsInput(PageInput):
    resolved: bool = False  # true shows the old ones
