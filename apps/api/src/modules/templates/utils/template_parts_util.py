"""Read the parts of a template, and say if a campaign can use it."""

from typing import Any

from modules.templates.constants.template_constants import APPROVED, Problem
from modules.templates.utils.template_variables_util import find_variables

SIMPLE_PARTS = {"HEADER", "BODY", "FOOTER", "BUTTONS"}
SIMPLE_BUTTONS = {"QUICK_REPLY", "URL", "PHONE_NUMBER"}

Parts = list[dict[str, Any]]


def _text(value: Any) -> str:
    return value if isinstance(value, str) else ""


def part_text(parts: Parts, kind: str) -> str:
    """The text of the BODY, HEADER or FOOTER, or nothing."""
    return next((_text(part.get("text")) for part in parts if _kind(part) == kind), "")


def button_texts(parts: Parts) -> list[str]:
    return [_text(button.get("text")) for button in _buttons(parts)]


def find_problem(status: str, category: str, parts: Parts) -> Problem | None:
    """None means that the variables of the body are all we need to send it."""
    if status != APPROVED:
        return Problem.NOT_APPROVED
    if category.upper() == "AUTHENTICATION":
        return Problem.LOGIN_CODE
    if not part_text(parts, "BODY") or {_kind(part) for part in parts} - SIMPLE_PARTS:
        return Problem.NOT_SUPPORTED
    for header in (part for part in parts if _kind(part) == "HEADER"):
        if _text(header.get("format")).upper() != "TEXT":
            return Problem.HEADER_NEEDS_FILE
        if find_variables(_text(header.get("text"))):
            return Problem.HEADER_VARIABLE
    for button in _buttons(parts):
        if _kind(button) not in SIMPLE_BUTTONS:
            return Problem.NOT_SUPPORTED
        if find_variables(_text(button.get("url"))):
            return Problem.BUTTON_VARIABLE
    return None


def _kind(part: dict[str, Any]) -> str:
    return _text(part.get("type")).upper()


def _buttons(parts: Parts) -> Parts:
    lists = [part.get("buttons") for part in parts if _kind(part) == "BUTTONS"]
    return [
        button
        for buttons in lists
        if isinstance(buttons, list)
        for button in buttons
        if isinstance(button, dict)
    ]
