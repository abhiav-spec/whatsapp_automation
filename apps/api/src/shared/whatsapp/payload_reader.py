"""Read webhooks. Meta adds new fields and values at any time, so anything strange is left out."""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from shared.utils.time_util import now

MAX_ID = 500
MAX_TEXT = 4096  # the longest WhatsApp text


@dataclass(frozen=True)
class Person:
    """A customer with a WhatsApp username can come without a phone number."""

    phone: str | None
    user_id: str | None


@dataclass(frozen=True)
class StatusReport:
    wamid: str
    status: str
    happened_at: datetime
    person: Person
    message_id: UUID | None  # our own ID, which we sent with the message
    error_code: int | None


@dataclass(frozen=True)
class Incoming:
    wamid: str
    sent_at: datetime
    person: Person
    kind: str  # text, button, image...
    text: str | None
    button_payload: str | None
    answers_wamid: str | None  # the message that the customer answered


@dataclass(frozen=True)
class Preference:
    value: str  # stop or resume
    happened_at: datetime
    person: Person


def items_of(payload: Any, phone_number_id: str | None) -> Iterator[tuple[str, dict[str, Any]]]:
    """Every message, status and preference in one webhook. Those for another number are left out."""
    for entry in _dicts(_get(payload, "entry")):
        for change in _dicts(entry.get("changes")):
            value = change.get("value")
            number = _get(_get(value, "metadata"), "phone_number_id")
            if phone_number_id is not None and number != phone_number_id:
                continue
            for name in ("messages", "statuses", "user_preferences"):
                yield from ((name, item) for item in _dicts(_get(value, name)))


def read_status(item: dict[str, Any]) -> StatusReport | None:
    wamid, status = _text(item.get("id"), MAX_ID), _text(item.get("status"), 40)
    if not wamid or not status:
        return None
    error = next(iter(_dicts(item.get("errors"))), {})
    code = error.get("code")
    return StatusReport(
        wamid=wamid,
        status=status,
        happened_at=_time(item.get("timestamp")),
        person=_person(item, "recipient_id", "recipient_user_id"),
        message_id=_uuid(item.get("biz_opaque_callback_data")),
        error_code=code if type(code) is int and abs(code) < 2**31 else None,
    )


def read_incoming(item: dict[str, Any]) -> Incoming | None:
    wamid = _text(item.get("id"), MAX_ID)
    if not wamid:
        return None
    kind = _text(item.get("type"), 40) or "unknown"
    content = _get(item, kind)
    if kind == "interactive":
        answer = _get(content, "button_reply") or _get(content, "list_reply")
        text, button = _get(answer, "title"), _get(answer, "id")
    elif kind == "button":
        text, button = _get(content, "text"), _get(content, "payload")
    else:
        text, button = _get(content, "body") or _get(content, "caption"), None
    return Incoming(
        wamid=wamid,
        sent_at=_time(item.get("timestamp")),
        person=_person(item, "from", "from_user_id"),
        kind=kind,
        text=_text(text, MAX_TEXT),
        button_payload=_text(button, MAX_TEXT),
        answers_wamid=_text(_get(item.get("context"), "id"), MAX_ID),
    )


def read_preference(item: dict[str, Any]) -> Preference | None:
    value = _text(item.get("value"), 40)
    if not value or item.get("category") != "marketing_messages":
        return None
    return Preference(value, _time(item.get("timestamp")), _person(item, "wa_id", "user_id"))


def _person(item: dict[str, Any], phone: str, user_id: str) -> Person:
    return Person(_text(item.get(phone), 40), _text(item.get(user_id), 200))


def _get(value: Any, name: str) -> Any:
    return value.get(name) if isinstance(value, dict) else None


def _dicts(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _text(value: Any, longest: int) -> str | None:
    return value[:longest] if isinstance(value, str) and value.strip() else None


def _uuid(value: Any) -> UUID | None:
    try:
        return UUID(value) if isinstance(value, str) else None
    except ValueError:
        return None


def _time(value: Any) -> datetime:
    """Meta sends seconds since 1970. A missing or impossible time becomes now."""
    try:
        return min(datetime.fromtimestamp(int(value), UTC), now())
    except (TypeError, ValueError, OverflowError, OSError):
        return now()
