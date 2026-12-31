"""Calls the Cloud API."""

import re
from dataclasses import dataclass
from typing import Annotated, Any

import httpx
from fastapi import Depends, Request

from shared.config.settings import Settings

TIMEOUT = httpx.Timeout(10)
NUMBER_FIELDS = "display_phone_number,quality_rating,status,whatsapp_business_manager_messaging_limit"
LIMIT = re.compile(r"TIER_(\d{1,6})(K?)")
WORD = re.compile(r"[A-Z_]{1,40}")


class WhatsAppError(Exception):
    """Meta did not do what we asked. Holds no text from Meta, because that can contain details."""


class NoAnswer(WhatsAppError):
    """No connection, no answer in time, or an answer that makes no sense."""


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


class WhatsAppClient:
    def __init__(self, settings: Settings) -> None:
        self.phone_number_id = settings.whatsapp_phone_number_id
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

    async def _get(self, path: str, query: dict[str, str]) -> dict[str, Any]:
        try:
            answer = await self._http.get(path, params=query)
            data = answer.json()
        except (httpx.HTTPError, ValueError) as error:
            # "from None", because the original error can hold the request with the token.
            raise NoAnswer(type(error).__name__) from None
        if not isinstance(data, dict):
            raise NoAnswer("Not an object")
        if "error" in data:
            code = data["error"].get("code") if isinstance(data["error"], dict) else None
            raise Refused(code if type(code) is int else None)
        if answer.status_code != 200:
            raise NoAnswer(f"Status {answer.status_code}")
        return data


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
