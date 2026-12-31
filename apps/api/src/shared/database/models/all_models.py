"""Loads every table. Tables point at each other, so a program that knows only some of them fails."""

from shared.database.models import (  # noqa: F401
    alert,
    audit_log,
    campaign,
    consent,
    contact,
    import_file,
    message,
    template,
    user,
    whatsapp_account,
)
