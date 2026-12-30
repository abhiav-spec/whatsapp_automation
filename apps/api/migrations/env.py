"""Runs database changes with the address from DATABASE_URL."""

from alembic import context
from sqlalchemy import create_engine

from shared.config.settings import get_database_settings
from shared.database.engine import CONNECT_ARGS


def run() -> None:
    if context.is_offline_mode():
        raise SystemExit("Offline mode is not supported. Run: alembic upgrade head")
    engine = create_engine(get_database_settings().sqlalchemy_url, connect_args=CONNECT_ARGS)
    with engine.connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run()
