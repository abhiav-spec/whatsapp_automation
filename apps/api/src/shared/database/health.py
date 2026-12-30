"""Database check."""

from dataclasses import dataclass
from time import perf_counter

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine


@dataclass(frozen=True)
class DatabaseHealth:
    database: str
    server_version: str
    encrypted: bool
    milliseconds: int


async def check_database(engine: AsyncEngine) -> DatabaseHealth:
    """Connect and run one small query. Raises SQLAlchemyError if the database cannot be used."""
    started = perf_counter()
    async with engine.connect() as connection:
        row = (
            await connection.execute(text("SELECT current_database(), current_setting('server_version')"))
        ).one()
        raw = await connection.get_raw_connection()
        encrypted = bool(raw.driver_connection.pgconn.ssl_in_use)
    return DatabaseHealth(row[0], row[1], encrypted, round((perf_counter() - started) * 1000))
