"""Filters and page."""

from modules.contacts.validations.contact_filters import ContactFilters
from shared.utils.pagination_util import PageInput


class ListContactsInput(ContactFilters, PageInput):
    pass
