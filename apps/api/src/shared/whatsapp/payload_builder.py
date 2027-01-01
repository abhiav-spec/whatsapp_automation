"""Build messages."""

from typing import Any
from uuid import UUID


def template_message(
    message_id: UUID, phone: str, name: str, language: str, variables: list[str], values: dict[str, str]
) -> dict[str, Any]:
    """variables is the order in the template. Meta sends message_id back with every status."""
    template: dict[str, Any] = {"name": name, "language": {"code": language}}
    if variables:
        with_names = not all(variable.isdecimal() for variable in variables)
        parameters = [
            {"type": "text", **({"parameter_name": variable} if with_names else {}), "text": values[variable]}
            for variable in variables
        ]
        template["components"] = [{"type": "body", "parameters": parameters}]
    return {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": phone,
        "type": "template",
        "template": template,
        "biz_opaque_callback_data": str(message_id),
    }


def text_message(reply_id: UUID, phone: str | None, user_id: str | None, text: str) -> dict[str, Any]:
    """Allowed only within 24 hours after the customer wrote. Without a number, Meta's user ID is used."""
    return {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        **({"to": phone} if phone else {"recipient": user_id}),
        "type": "text",
        "text": {"body": text},
        "biz_opaque_callback_data": str(reply_id),
    }
