"""Reads and checks environment settings.

Values come from real environment variables first, then from apps/api/.env.
"""

import re
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit

from cryptography.fernet import Fernet
from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class DatabaseSettings(BaseSettings):
    # hide_input_in_errors keeps a wrong value, such as a password, out of error messages.
    # env_ignore_empty means a blank line in .env uses the default.
    model_config = SettingsConfigDict(
        env_file=ENV_FILE, extra="ignore", hide_input_in_errors=True, env_ignore_empty=True
    )

    database_url: SecretStr

    @field_validator("database_url")
    @classmethod
    def must_be_postgresql(cls, value: SecretStr) -> SecretStr:
        try:
            url = make_url(value.get_secret_value().strip())
        except (ArgumentError, ValueError):
            raise ValueError("must look like postgresql://user:password@host/database") from None
        if url.get_backend_name() not in {"postgresql", "postgres"} or not url.host or not url.database:
            raise ValueError("must look like postgresql://user:password@host/database")
        return value

    @property
    def sqlalchemy_url(self) -> URL:
        """The same address, using the psycopg driver."""
        return make_url(self.database_url.get_secret_value().strip()).set(drivername="postgresql+psycopg")


class Settings(DatabaseSettings):
    environment: Literal["development", "production"] = "development"
    jwt_secret: SecretStr
    otp_encryption_key: SecretStr
    phone_hash_secret: SecretStr
    admin_portal_origin: str = "http://localhost:5173"
    staff_portal_origin: str = "http://localhost:5174"
    # The API also starts without these four, so the rest can be used before Meta is set up.
    whatsapp_access_token: SecretStr | None = None
    whatsapp_phone_number_id: str | None = None
    whatsapp_messaging_account_id: str | None = None
    graph_api_version: str | None = None
    rabbitmq_url: SecretStr | None = None  # without it, nothing is sent
    meta_app_secret: SecretStr | None = None  # without these two, nothing is received
    webhook_verify_token: SecretStr | None = None
    marketing_rate_inr: Decimal = Field(Decimal("0.8631"), gt=0, lt=100)  # for one message, before GST
    max_marketing_per_7_days: int = Field(2, ge=1, le=50)  # for one customer
    require_admin_approval: bool = False
    graph_api_address: str = "https://graph.facebook.com"  # changed only by tests

    @field_validator("jwt_secret", "phone_hash_secret")
    @classmethod
    def must_be_long(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 43:
            raise ValueError("is too short. Create one with: python -m core.cli create-secrets")
        return value

    @field_validator("otp_encryption_key")
    @classmethod
    def must_be_a_key(cls, value: SecretStr) -> SecretStr:
        try:
            Fernet(value.get_secret_value())
        except ValueError:
            raise ValueError("is not valid. Create one with: python -m core.cli create-secrets") from None
        return value

    @field_validator("admin_portal_origin", "staff_portal_origin")
    @classmethod
    def no_trailing_slash(cls, value: str) -> str:
        return value.rstrip("/")

    @field_validator("whatsapp_access_token", "meta_app_secret", "webhook_verify_token")
    @classmethod
    def must_be_one_word(cls, value: SecretStr | None) -> SecretStr | None:
        if value and not re.fullmatch(r"[!-~]+", value.get_secret_value()):
            raise ValueError("must be the value only, without spaces")
        return value

    @field_validator("whatsapp_phone_number_id", "whatsapp_messaging_account_id")
    @classmethod
    def must_be_an_id(cls, value: str | None) -> str | None:
        if value and not re.fullmatch(r"[0-9]{5,30}", value):
            raise ValueError("must be the ID from Meta's page, digits only. It is not the phone number")
        return value

    @field_validator("graph_api_version")
    @classmethod
    def must_be_a_version(cls, value: str | None) -> str | None:
        if value and not re.fullmatch(r"v[0-9]{1,3}\.[0-9]", value):
            raise ValueError("must look like v25.0")
        return value

    @field_validator("rabbitmq_url")
    @classmethod
    def must_be_rabbitmq(cls, value: SecretStr | None) -> SecretStr | None:
        url = urlsplit(value.get_secret_value()) if value else None
        if url and (url.scheme not in {"amqp", "amqps"} or not url.hostname):
            raise ValueError("must look like amqp://user:password@host:5672/")
        return value

    @field_validator("graph_api_address")
    @classmethod
    def must_be_safe(cls, value: str) -> str:
        url = urlsplit(value)  # the access token is sent here
        if url.scheme != "https" and url.hostname not in {"localhost", "127.0.0.1"}:
            raise ValueError("must start with https://")
        return value.rstrip("/")

    @model_validator(mode="after")
    def production_needs_https(self) -> Self:
        origins = (self.admin_portal_origin, self.staff_portal_origin)
        if self.is_production and not all(origin.startswith("https://") for origin in origins):
            raise ValueError("ADMIN_PORTAL_ORIGIN and STAFF_PORTAL_ORIGIN must start with https://")
        return self

    @property
    def missing_whatsapp_settings(self) -> list[str]:
        names = (
            "whatsapp_access_token",
            "whatsapp_phone_number_id",
            "whatsapp_messaging_account_id",
            "graph_api_version",
        )
        return [name.upper() for name in names if not getattr(self, name)]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_database_settings() -> DatabaseSettings:
    return DatabaseSettings()


@lru_cache
def get_settings() -> Settings:
    return Settings()
