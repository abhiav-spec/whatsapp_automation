"""Shown once, while the admin connects the authenticator app."""

from pydantic import BaseModel


class SetupOtpDto(BaseModel):
    secret: str  # for typing by hand
    uri: str  # for the QR code
