"""Reads and checks environment settings.

Values come from real environment variables first, then from apps/api/.env.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    # hide_input_in_errors keeps a wrong value, such as a password, out of error messages.
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore", hide_input_in_errors=True)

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
        """The same address, using the async psycopg driver."""
        return make_url(self.database_url.get_secret_value().strip()).set(drivername="postgresql+psycopg")


@lru_cache
def get_settings() -> Settings:
    return Settings()
