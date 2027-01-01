"""Commands run from a terminal, in apps/api.

python -m core.cli check-db          check the database connection
python -m core.cli check-whatsapp    check the WhatsApp settings with Meta
python -m core.cli create-secrets    fill in the blank secrets in .env
python -m core.cli create-admin      create the first admin
python -m core.cli reset-password    give an account a temporary password
python -m core.cli reset-otp         remove an account's OTP, for a lost phone
python -m core.cli add-example-replies   example automatic replies, for the test number
"""

import argparse
import asyncio
import re
import secrets
import sys
from collections.abc import Awaitable, Callable
from getpass import getpass
from pathlib import Path

from cryptography.fernet import Fernet
from pydantic import TypeAdapter, ValidationError
from sqlalchemy.exc import ProgrammingError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from core.admin_commands import create_first_admin, reset_otp, reset_password
from core.example_replies import add_example_replies
from modules.whatsapp_account.dto.get_account_status_dto import AccountStatusDto
from modules.whatsapp_account.services.get_account_status_service import get_account_status
from modules.whatsapp_account.services.refresh_account_service import refresh_account
from shared.config.settings import ENV_FILE, get_database_settings, get_settings
from shared.database.engine import create_engine
from shared.database.health import DatabaseHealth, check_database
from shared.errors.app_errors import AppError
from shared.utils.text_types import Email
from shared.whatsapp.client import create_whatsapp_client

# Part of the server's message -> what to do. The first match is used.
HINTS = (
    (
        "password authentication failed",
        "The user name or password is wrong. Copy the address from Neon again.",
    ),
    ("does not exist", "The database or user name in the address does not exist."),
    ("resolve", "The host name is wrong, or there is no internet connection."),
    ("name or service not known", "The host name is wrong, or there is no internet connection."),
    ("nodename nor servname", "The host name is wrong, or there is no internet connection."),
    ("timeout", "The database did not answer in time. Try once more; a sleeping Neon database can be slow."),
    ("connection refused", "Nothing is running at that address and port."),
    ("ssl", "The secure connection failed. Keep ?sslmode=require in the address."),
)

NEW_SECRETS: dict[str, Callable[[], str]] = {
    "JWT_SECRET": lambda: secrets.token_urlsafe(48),
    "OTP_ENCRYPTION_KEY": lambda: Fernet.generate_key().decode(),
    "PHONE_HASH_SECRET": lambda: secrets.token_urlsafe(48),
    "WEBHOOK_VERIFY_TOKEN": lambda: secrets.token_urlsafe(32),
}


async def _with_engine(work: Callable[..., Awaitable]):
    engine = create_engine(get_database_settings().sqlalchemy_url)
    try:
        return await work(engine)
    finally:
        await engine.dispose()


def _with_session(work: Callable[[AsyncSession], Awaitable[None]]) -> None:
    async def run(engine) -> None:
        async with AsyncSession(engine) as db:
            await work(db)

    asyncio.run(_with_engine(run))


def _ask_email() -> str:
    return TypeAdapter(Email).validate_python(input("Email: "))


def _ask_new_password(label: str) -> str:
    password = getpass(f"{label} (at least 12 characters, hidden while you type): ")
    if getpass("Type it again: ") != password:
        raise AppError("The two passwords are different. Nothing was changed.")
    return password


def check_db() -> None:
    health: DatabaseHealth = asyncio.run(_with_engine(check_database))
    print("Database connected")
    print(f"  Database:   {health.database}")
    print(f"  PostgreSQL: {health.server_version}")
    print(f"  Encrypted:  {'yes' if health.encrypted else 'no'}")
    print(f"  Time:       {health.milliseconds} ms")


CHECK_HINTS = {
    "no_answer": "Meta did not answer. Check your internet connection and try again.",
    "token_expired": "The access token no longer works. Create a new one on Meta's page and put it in .env.",
    "refused": "Meta refused. Check the phone number ID, and that the token may use this account.",
}


def check_whatsapp() -> None:
    """Ask Meta now, and save the answer as the hourly check does."""
    settings = get_settings()
    whatsapp = create_whatsapp_client(settings)
    if whatsapp is None:
        raise AppError(f"Fill in these settings first: {', '.join(settings.missing_whatsapp_settings)}")

    async def ask(engine) -> AccountStatusDto:
        try:
            async with AsyncSession(engine, expire_on_commit=False) as db:
                await refresh_account(db, whatsapp)
                return await get_account_status(db, settings)
        finally:
            await whatsapp.close()

    status = asyncio.run(_with_engine(ask))
    if status.check_error:
        raise AppError(CHECK_HINTS.get(status.check_error, f"Meta reports a problem: {status.check_error}"))
    print("WhatsApp connected")
    print(f"  Number:      {status.display_phone}")
    print(f"  Status:      {status.number_status or 'not known'}")
    print(f"  Quality:     {status.quality_rating or 'not known'}")
    print(f"  Daily limit: {'unlimited' if status.is_unlimited else status.daily_limit}")
    if status.sending_paused:
        print(f"  Sending is paused: {status.pause_reason}. An admin must start it again.")


def create_secrets(env_file: Path = ENV_FILE) -> None:
    """Fill in blank secrets only. A secret that has a value is never replaced."""
    if not env_file.exists():
        raise AppError(f"{env_file} does not exist. Copy .env.example to .env first.")
    text = env_file.read_text(encoding="utf-8")
    for name, create in NEW_SECRETS.items():
        line = re.search(rf"^{name}=(.*)$", text, re.MULTILINE)
        if line is None:
            text = text.rstrip("\n") + f"\n{name}={create()}\n"
        elif not re.sub(r"(^|\s)#.*", "", line[1]).strip(" \"'"):
            text = text[: line.start()] + f"{name}={create()}" + text[line.end() :]
        else:
            print(f"{name}: already set, not changed")
            continue
        print(f"{name}: created")
    env_file.write_text(text, encoding="utf-8")
    env_file.chmod(0o600)


def create_admin() -> None:
    name = input("Name: ").strip()
    if not name:
        raise AppError("The name cannot be empty.")
    email, password = _ask_email(), _ask_new_password("Password")
    _with_session(lambda db: create_first_admin(db, name, email, password))
    print(f"Admin created: {email}. OTP is set up at the first login.")


def reset_password_command() -> None:
    email, password = _ask_email(), _ask_new_password("Temporary password")
    _with_session(lambda db: reset_password(db, email, password))
    print("Password reset. All logins ended, and a new password must be set at the next login.")


def reset_otp_command() -> None:
    email = _ask_email()
    if input(f"Remove OTP for {email}? Type yes: ").strip().lower() != "yes":
        raise AppError("Nothing was changed.")
    _with_session(lambda db: reset_otp(db, email))
    print("OTP removed. All logins ended, and OTP is set up again at the next login.")


def add_example_replies_command() -> None:
    if get_settings().environment == "production":
        raise AppError("Examples are only for testing. Write the real replies in the Admin portal.")

    async def add(db: AsyncSession) -> None:
        added = await add_example_replies(db)
        print("\n".join(f"Added: {name}" for name in added) or "Nothing was added. They exist already.")

    _with_session(add)


COMMANDS = {
    "check-db": check_db,
    "check-whatsapp": check_whatsapp,
    "create-secrets": create_secrets,
    "create-admin": create_admin,
    "reset-password": reset_password_command,
    "reset-otp": reset_otp_command,
    "add-example-replies": add_example_replies_command,
}


def _explain(error: Exception) -> str:
    if isinstance(error, AppError):
        return error.message
    if isinstance(error, ValidationError):
        if error.title in {"DatabaseSettings", "Settings"}:
            lines = [
                f"  {str(e['loc'][0]).upper() if e['loc'] else 'Settings'}: {e['msg']}"
                for e in error.errors()
            ]
            return "\n".join(["Settings problem:", *lines, f"Fix it in {ENV_FILE}"])
        return "That is not a valid email."
    # The original message can contain the address, so only a hint is shown.
    message = str(getattr(error, "orig", None) or error).lower()
    if isinstance(error, ProgrammingError) and ("relation" in message or "column" in message):
        return "The tables are missing or old. Run: python -m alembic upgrade head"
    hint = next((text for part, text in HINTS if part in message), "Check DATABASE_URL.")
    return f"Could not use the database. {hint}"


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m core.cli", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("command", choices=COMMANDS)
    try:
        COMMANDS[parser.parse_args().command]()
    except (AppError, ValidationError, SQLAlchemyError) as error:
        print(_explain(error), file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. Nothing was changed.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
