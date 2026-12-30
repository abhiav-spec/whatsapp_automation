"""The shape of every error answer."""

from pydantic import BaseModel


class ErrorBody(BaseModel):
    code: str
    message: str
    fields: dict[str, str] | None = None
    request_id: str | None = None


class ErrorDto(BaseModel):
    error: ErrorBody
