"""Loads every table. Tables point at each other, so a program that knows only some of them fails."""

from shared.database.models import (  # noqa: F401
    alert,
    audit_log,
    auto_reply,
    campaign,
    consent,
    contact,
    follow_up,
    import_file,
    inbound_message,
    message,
    template,
    user,
    webhook_event,
    whatsapp_account,
)
