"""Reads and checks environment settings.

Values come from real environment variables first, then from apps/api/.env.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from cryptography.fernet import Fernet
from pydantic import SecretStr, field_validator, model_validator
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

    @model_validator(mode="after")
    def production_needs_https(self) -> Self:
        origins = (self.admin_portal_origin, self.staff_portal_origin)
        if self.is_production and not all(origin.startswith("https://") for origin in origins):
            raise ValueError("ADMIN_PORTAL_ORIGIN and STAFF_PORTAL_ORIGIN must start with https://")
        return self

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_database_settings() -> DatabaseSettings:
    return DatabaseSettings()


@lru_cache
def get_settings() -> Settings:
    return Settings()
