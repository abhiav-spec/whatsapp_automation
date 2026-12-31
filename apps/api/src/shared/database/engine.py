"""Connection pool."""

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from shared.database.models import all_models  # noqa: F401 - every program needs all tables

CONNECT_ARGS = {
    "connect_timeout": 30,  # a sleeping Neon database needs time to wake
    "prepare_threshold": None,  # works with Neon's pooled address too
}


def create_engine(url: URL) -> AsyncEngine:
    # pool_pre_ping replaces connections the server closed while idle.
    # hide_parameters keeps values, such as hashes, out of error messages.
    return create_async_engine(url, pool_pre_ping=True, hide_parameters=True, connect_args=CONNECT_ARGS)
