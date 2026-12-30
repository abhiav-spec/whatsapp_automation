"""Connection pool."""

from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine


def create_engine(url: URL) -> AsyncEngine:
    return create_async_engine(
        url,
        pool_pre_ping=True,  # replaces connections the server closed while idle
        connect_args={
            "connect_timeout": 15,  # a sleeping Neon database needs a few seconds to wake
            "prepare_threshold": None,  # works with Neon's pooled address too
        },
    )
