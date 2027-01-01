"""Spot repeated events."""

import hashlib
import json
from typing import Any


def event_key(name: str, item: dict[str, Any]) -> str:
    """The same news always gets the same key. Hashed, because Meta's IDs can contain a phone number."""
    if name == "user_preferences":
        about: Any = item
    else:
        about = [item.get("id"), item.get("status")]  # a status comes once for each step
    text = json.dumps([name, about], sort_keys=True)
    return f"{name}:{hashlib.sha256(text.encode()).hexdigest()}"
