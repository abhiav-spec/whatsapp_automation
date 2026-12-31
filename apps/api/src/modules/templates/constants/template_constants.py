"""Statuses, reasons and times."""

from datetime import timedelta
from enum import StrEnum

APPROVED = "APPROVED"
DELETED = "DELETED"  # also set by us, when Meta no longer lists the template

SYNC_EVERY = timedelta(days=1)
RETRY_AFTER = timedelta(hours=1)


class Problem(StrEnum):
    """Why a campaign cannot use a template."""

    NOT_APPROVED = "not_approved"
    LOGIN_CODE = "login_code"
    HEADER_NEEDS_FILE = "header_needs_file"
    HEADER_VARIABLE = "header_variable"
    BUTTON_VARIABLE = "button_variable"
    NOT_SUPPORTED = "not_supported"
