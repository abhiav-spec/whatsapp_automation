"""Calls the Cloud API."""

import json
import re
from dataclasses import dataclass
from typing import Annotated, Any

import httpx
from fastapi import Depends, Request

from shared.config.settings import Settings

TIMEOUT = httpx.Timeout(10)
SEND_TIMEOUT = httpx.Timeout(30, connect=10)  # an unclear result is worse than a slow one
NUMBER_FIELDS = "display_phone_number,quality_rating,status,whatsapp_business_manager_messaging_limit"
TEMPLATE_FIELDS = "id,name,language,category,status,components"
MAX_PAGES = 200
LIMIT = re.compile(r"TIER_(\d{1,6})(K?)")
WORD = re.compile(r"[A-Z_]{1,40}")


class WhatsAppError(Exception):
    """Meta did not do what we asked. Holds no text from Meta, because that can contain details."""


class NoAnswer(WhatsAppError):
    """No connection, no answer in time, or an answer that makes no sense."""


class NotSent(NoAnswer):
    """There was no connection at all, so Meta cannot have received anything."""


class Refused(WhatsAppError):
    """Meta answered with an error."""

    def __init__(self, code: int | None) -> None:
        self.code = code
        super().__init__(f"Meta error {code}")


@dataclass(frozen=True)
class PhoneNumber:
    display_phone: str | None
    quality_rating: str | None
    status: str | None
    daily_limit: int | None  # None if Meta has not set one, or sent something new
    is_unlimited: bool


@dataclass(frozen=True)
class MetaTemplate:
    id: str
    name: str
    language: str
    category: str
    status: str
    components: list[dict[str, Any]]


class WhatsAppClient:
    def __init__(self, settings: Settings) -> None:
        self.phone_number_id = settings.whatsapp_phone_number_id
        self._messaging_account_id = settings.whatsapp_messaging_account_id
        self._http = httpx.AsyncClient(
            base_url=f"{settings.graph_api_address}/{settings.graph_api_version}",
            headers={"Authorization": f"Bearer {settings.whatsapp_access_token.get_secret_value()}"},
            timeout=TIMEOUT,
        )

    async def close(self) -> None:
        await self._http.aclose()

    async def get_phone_number(self) -> PhoneNumber:
        data = await self._get(f"/{self.phone_number_id}", {"fields": NUMBER_FIELDS})
        if data.get("id") != self.phone_number_id:
            raise NoAnswer("The answer is not about our number")
        limit = _word(data.get("whatsapp_business_manager_messaging_limit"), r"[A-Z0-9_]{1,40}")
        display = data.get("display_phone_number")
        return PhoneNumber(
            display_phone=display[:40] if isinstance(display, str) and display.isprintable() else None,
            quality_rating=_word(data.get("quality_rating")),
            status=_word(data.get("status")),
            daily_limit=_read_limit(limit),
            is_unlimited=limit == "TIER_UNLIMITED",
        )

    async def get_templates(self) -> list[MetaTemplate]:
        """All templates, or an error. Never only a part of them."""
        found: list[MetaTemplate] = []
        query = {"fields": TEMPLATE_FIELDS, "limit": "100"}
        for _ in range(MAX_PAGES):
            data = await self._get(f"/{self._messaging_account_id}/message_templates", query)
            if not isinstance(data.get("data"), list):
                raise NoAnswer("No list of templates")
            found += map(_read_template, data["data"])
            # Only the cursor is used. The complete "next" address could lead to another server.
            paging = data.get("paging")
            if not isinstance(paging, dict) or not paging.get("next"):
                return found
            cursors = paging.get("cursors")
            after = cursors.get("after") if isinstance(cursors, dict) else None
            if not isinstance(after, str) or after == query.get("after"):
                raise NoAnswer("No next page")
            query["after"] = after
        raise NoAnswer("Too many pages")

    async def send(self, payload: dict[str, Any]) -> str:
        """Return Meta's message ID. After NoAnswer nobody knows if the message was sent, except NotSent."""
        path = f"/{self.phone_number_id}/messages"
        data = await self._ask("POST", path, json=payload, timeout=SEND_TIMEOUT)
        messages = data.get("messages")
        first = messages[0] if isinstance(messages, list) and messages else None
        message_id = first.get("id") if isinstance(first, dict) else None
        if not isinstance(message_id, str) or not 0 < len(message_id) <= 500:
            raise NoAnswer("No message ID")
        return message_id

    async def _get(self, path: str, query: dict[str, str]) -> dict[str, Any]:
        return await self._ask("GET", path, params=query)

    async def _ask(self, method: str, path: str, **details: Any) -> dict[str, Any]:
        try:
            answer = await self._http.request(method, path, **details)
            data = answer.json()
            text = json.dumps(data, ensure_ascii=False).encode()  # fails for broken Unicode
        except (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout) as error:
            raise NotSent(type(error).__name__) from None
        except (httpx.HTTPError, ValueError) as error:
            # "from None", because the original error can hold the request with the token.
            raise NoAnswer(type(error).__name__) from None
        if not isinstance(data, dict) or rb"\u0000" in text:  # PostgreSQL refuses a zero byte
            raise NoAnswer("Not usable")
        if "error" in data:
            code = data["error"].get("code") if isinstance(data["error"], dict) else None
            raise Refused(code if type(code) is int else None)
        if answer.status_code != 200:
            raise NoAnswer(f"Status {answer.status_code}")
        return data


def _read_template(data: Any) -> MetaTemplate:
    if isinstance(data, dict):
        texts = [data.get(name) for name in ("id", "name", "language", "category", "status")]
        parts = data.get("components")
        good_parts = isinstance(parts, list) and all(isinstance(part, dict) for part in parts)
        if good_parts and all(isinstance(text, str) and 0 < len(text) <= 600 for text in texts):
            return MetaTemplate(*texts, components=parts)
    raise NoAnswer("A template is not complete")


def _word(value: Any, pattern: str | re.Pattern = WORD) -> str | None:
    return value if isinstance(value, str) and re.fullmatch(pattern, value) else None


def _read_limit(tier: str | None) -> int | None:
    found = LIMIT.fullmatch(tier or "")
    return (int(found[1]) * (1000 if found[2] else 1) or None) if found else None


def create_whatsapp_client(settings: Settings) -> WhatsAppClient | None:
    """None until the WhatsApp settings are filled in."""
    return None if settings.missing_whatsapp_settings else WhatsAppClient(settings)


def get_whatsapp(request: Request) -> WhatsAppClient | None:
    return request.app.state.whatsapp


WhatsApp = Annotated[WhatsAppClient | None, Depends(get_whatsapp)]
