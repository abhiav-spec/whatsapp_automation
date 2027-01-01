"""Shared test setup.

Integration tests start the real API on a free port and use a real PostgreSQL database.
Set TEST_DATABASE_URL to an empty database whose name ends in _test. All its data is deleted.
"""

import os
import secrets
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator
from itertools import count
from pathlib import Path

import psycopg
import pytest
import uvicorn
from cryptography.fernet import Fernet
from factories import Browser, Database, save_user
from fake_meta.server import APP_SECRET, PHONE_NUMBER_ID, TOKEN, VERIFY_TOKEN, FakeMeta
from fastapi import Depends, FastAPI
from sqlalchemy.engine import make_url

from core.server import create_app
from shared.config.settings import Settings
from shared.constants.roles import Role
from shared.middleware.rate_limit import RateLimiter
from shared.middleware.require_role import require_role

API_FOLDER = Path(__file__).resolve().parents[1]
STOP_REPLY = (
    (API_FOLDER / "migrations/versions/0001_initial_schema.sql")
    .read_text()
    .partition("-- STOP must work from day one.")[2]
    .partition("\n")[2]
)


def make_settings(**changes) -> Settings:
    values = {
        "database_url": "postgresql://nobody@localhost/nothing_test",
        "jwt_secret": secrets.token_urlsafe(48),
        "otp_encryption_key": Fernet.generate_key().decode(),
        "phone_hash_secret": secrets.token_urlsafe(48),
        "environment": "development",
        "admin_portal_origin": "http://localhost:5173",
        "staff_portal_origin": "http://localhost:5174",
    }
    return Settings(_env_file=None, **{**values, **changes})  # never reads your .env


@pytest.fixture
def new_settings() -> Callable[..., Settings]:
    return make_settings


@pytest.fixture(scope="session")
def database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL", "")
    if not url:
        if os.environ.get("CI"):
            pytest.fail("TEST_DATABASE_URL is missing, so the tests that matter most would not run")
        pytest.skip("TEST_DATABASE_URL is not set")
    if not (make_url(url).database or "").endswith("_test"):
        pytest.exit("The test database name must end in _test, because all its data is deleted", 1)
    with psycopg.connect(url, autocommit=True) as connection:
        connection.execute("drop schema public cascade")
        connection.execute("create schema public")
    subprocess.run(  # noqa: S603 - the same command that is used on a server
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=API_FOLDER,
        env={**os.environ, "DATABASE_URL": url},
        check=True,
    )
    return url


@pytest.fixture(scope="session")
def fake_meta() -> Iterator[FakeMeta]:
    server = FakeMeta()
    yield server
    server.close()


@pytest.fixture
def meta(fake_meta: FakeMeta) -> FakeMeta:
    """The pretend WhatsApp server, giving good answers again."""
    fake_meta.reset()
    return fake_meta


@pytest.fixture(scope="session")
def whatsapp_settings(fake_meta: FakeMeta) -> dict[str, str]:
    return {
        "whatsapp_access_token": TOKEN,
        "whatsapp_phone_number_id": PHONE_NUMBER_ID,
        "whatsapp_messaging_account_id": "200000000000002",
        "graph_api_version": "v25.0",
        "graph_api_address": fake_meta.address,
        "meta_app_secret": APP_SECRET,
        "webhook_verify_token": VERIFY_TOKEN,
    }


@pytest.fixture(scope="session")
def app(database_url: str, whatsapp_settings: dict[str, str]) -> FastAPI:
    app = create_app(make_settings(database_url=database_url, **whatsapp_settings))
    # No real API is for one role only yet, so these two stand in for them.
    for role in Role:
        rule = Depends(require_role(role))
        app.add_api_route(
            f"/api/v1/test/{role}-only",
            lambda: "ok",
            methods=["GET", "POST"],
            dependencies=[rule],
            include_in_schema=False,
        )
    return app


@pytest.fixture(scope="session")
def address(app: FastAPI) -> Iterator[str]:
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0, log_config=None))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    stop_at = time.monotonic() + 20
    while not server.started:
        if not thread.is_alive() or time.monotonic() > stop_at:
            pytest.fail("The API did not start")
        time.sleep(0.02)
    yield f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"
    server.should_exit = True
    thread.join(10)


@pytest.fixture
def db(database_url: str, app: FastAPI) -> Iterator[Database]:
    database = Database(database_url)
    database.rows(
        "truncate users, alerts, audit_logs, contacts, tags, suppressed_phones, templates,"
        " whatsapp_account cascade"
    )
    # "truncate users" empties this table too, so the reply that the migration adds is put back.
    database.rows(STOP_REPLY)
    app.state.rate_limiter = RateLimiter()
    yield database
    database.close()


@pytest.fixture
def open_browser(address: str, db: Database) -> Iterator[Callable[[str], Browser]]:
    browsers: list[Browser] = []

    def open_one(portal: str) -> Browser:
        browsers.append(Browser(address, portal))
        return browsers[-1]

    yield open_one
    for browser in browsers:
        browser.http.close()


@pytest.fixture
def admin(db: Database, open_browser: Callable[[str], Browser]) -> Browser:
    """The browser of an admin who has finished the login."""
    return log_in_admin(db, open_browser, "admin@example.com")


def log_in_admin(db: Database, open_browser: Callable[[str], Browser], email: str) -> Browser:
    browser = open_browser("admin")
    browser.user = save_user(db, Role.ADMIN, email=email)
    browser.login(email)
    browser.set_up_otp()
    return browser


@pytest.fixture
def new_admin(db: Database, open_browser: Callable[[str], Browser]) -> Callable[[str], Browser]:
    return lambda email: log_in_admin(db, open_browser, email)


@pytest.fixture
def staff(db: Database, open_browser: Callable[[str], Browser]) -> Browser:
    """The browser of a logged-in staff member."""
    browser = open_browser("staff")
    browser.user = save_user(db)
    browser.login(browser.user.email)
    return browser


@pytest.fixture
def add_contact(staff: Browser) -> Callable[..., dict]:
    """Add a made-up customer through the API."""
    numbers = count(9000000001)

    def add(**details) -> dict:
        answer = staff.post("/contacts", {"phone": str(next(numbers)), **details})
        assert answer.status_code == 201, answer.text
        return answer.json()

    return add


@pytest.fixture
def add_tag(staff: Browser) -> Callable[[str], str]:
    return lambda name: staff.post("/tags", {"name": name}).json()["id"]
