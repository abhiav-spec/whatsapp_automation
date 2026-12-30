"""Commands run from a terminal.

python -m core.cli check-db    check the database connection
"""

import argparse
import asyncio
import sys

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from shared.config.settings import ENV_FILE, get_settings
from shared.database.engine import create_engine
from shared.database.health import DatabaseHealth, check_database

# Part of the server's message -> what to do. The first match is used.
HINTS = (
    ("password authentication failed", "The user name or password is wrong. Copy the address from Neon again."),
    ("does not exist", "The database or user name in the address does not exist."),
    ("resolve", "The host name is wrong, or there is no internet connection."),
    ("name or service not known", "The host name is wrong, or there is no internet connection."),
    ("nodename nor servname", "The host name is wrong, or there is no internet connection."),
    ("timeout", "The database did not answer in time. Try once more; a sleeping Neon database can be slow."),
    ("connection refused", "Nothing is running at that address and port."),
    ("ssl", "The secure connection failed. Keep ?sslmode=require in the address."),
)


async def _check_database() -> DatabaseHealth:
    engine = create_engine(get_settings().sqlalchemy_url)
    try:
        return await check_database(engine)
    finally:
        await engine.dispose()


def check_db() -> int:
    try:
        health = asyncio.run(_check_database())
    except ValidationError as error:
        print("Settings problem:", file=sys.stderr)
        for item in error.errors():
            print(f"  {str(item['loc'][0]).upper()}: {item['msg']}", file=sys.stderr)
        print(f"Fix it in {ENV_FILE}", file=sys.stderr)
        return 1
    except SQLAlchemyError as error:
        # The original message can contain the address, so only a hint is shown.
        message = str(getattr(error, "orig", None) or error).lower()
        hint = next((text for part, text in HINTS if part in message), "Check DATABASE_URL.")
        print(f"Could not connect to the database. {hint}", file=sys.stderr)
        return 1
    print("Database connected")
    print(f"  Database:   {health.database}")
    print(f"  PostgreSQL: {health.server_version}")
    print(f"  Encrypted:  {'yes' if health.encrypted else 'no'}")
    print(f"  Time:       {health.milliseconds} ms")
    return 0


COMMANDS = {"check-db": check_db}


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m core.cli")
    parser.add_argument("command", choices=sorted(COMMANDS))
    return COMMANDS[parser.parse_args().command]()


if __name__ == "__main__":
    sys.exit(main())
