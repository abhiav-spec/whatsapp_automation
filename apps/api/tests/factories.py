"""Made-up test data. Never use real people or real numbers here."""

import time
from dataclasses import dataclass
from functools import lru_cache
from uuid import UUID

import httpx
import psycopg

from modules.auth.utils.otp_util import STEP_SECONDS, code_for_step
from modules.auth.utils.password_util import _hasher
from shared.constants.roles import Role

PASSWORD = "correct horse battery"
NEW_PASSWORD = "another good password"
# A template text, and what fills its variables
BODY = "Hi {{1}}, get {{2}} off."
VARIABLES = {"1": {"use": "customer_name", "text": "friend"}, "2": {"use": "text", "text": "20%"}}
ORIGINS = {"admin": "http://localhost:5173", "staff": "http://localhost:5174"}


class Database:
    """A direct connection, to prepare data and to check what was really saved."""

    def __init__(self, url: str) -> None:
        self._connection = psycopg.connect(url, autocommit=True)

    def rows(self, sql: str, *values) -> list[tuple]:
        cursor = self._connection.execute(sql, values)
        return cursor.fetchall() if cursor.description else []

    def one(self, sql: str, *values):
        return self.rows(sql, *values)[0][0]

    def close(self) -> None:
        self._connection.close()


@lru_cache
def _hash_once(password: str) -> str:
    return _hasher.hash(password)  # slow on purpose, so each password is hashed only once here


@dataclass(frozen=True)
class SavedUser:
    id: UUID
    email: str
    role: Role


def save_user(
    db: Database,
    role: Role = Role.STAFF,
    *,
    email: str | None = None,
    active: bool = True,
    temporary: bool = False,
) -> SavedUser:
    email = email or f"{role}@example.com"
    user_id = db.one(
        "insert into users (name, email, password_hash, role, is_active, must_change_password)"
        " values ('Test User', %s, %s, %s, %s, %s) returning id",
        email,
        _hash_once(PASSWORD),
        role.value,
        active,
        temporary,
    )
    return SavedUser(user_id, email, role)


class Browser:
    """One browser with its own cookies, open on one portal."""

    def __init__(self, address: str, portal: str) -> None:
        self.portal = portal
        self.csrf = ""
        self.user: SavedUser | None = None
        self.http = httpx.Client(
            base_url=address + "/api/v1",
            headers={"X-Portal": portal, "Origin": ORIGINS[portal]},
            timeout=20,
        )

    def get(self, path: str, **extra) -> httpx.Response:
        return self.http.get(path, **extra)

    def post(self, path: str, body: dict | None = None, **extra) -> httpx.Response:
        headers = {"X-CSRF-Token": self.csrf, **extra.pop("headers", {})}
        return self.http.post(path, json=body, headers=headers, **extra)

    def patch(self, path: str, body: dict, **extra) -> httpx.Response:
        return self.http.patch(path, json=body, headers={"X-CSRF-Token": self.csrf}, **extra)

    def upload(self, data: bytes, name: str = "customers.csv") -> httpx.Response:
        headers = {"X-CSRF-Token": self.csrf}
        return self.http.post("/contacts/import", files={"file": (name, data)}, headers=headers)

    def login(self, email: str, password: str = PASSWORD) -> httpx.Response:
        answer = self.post("/auth/login", {"email": email, "password": password})
        if answer.status_code == 200 and answer.json()["session"]:
            self.csrf = answer.json()["session"]["csrf_token"]
        return answer

    def set_up_otp(self) -> tuple[str, list[str]]:
        """Finish an admin's first login. Return the OTP secret and the recovery codes."""
        secret = self.post("/auth/otp/setup").json()["secret"]
        answer = self.post("/auth/otp/confirm", {"code": otp_code(secret)})
        assert answer.status_code == 200, answer.text
        self.csrf = answer.json()["session"]["csrf_token"]
        return secret, answer.json()["recovery_codes"]

    def cookie(self, kind: str) -> str | None:
        return self.http.cookies.get(f"{self.portal}_{kind}")

    def is_logged_in(self) -> bool:
        return self.get("/auth/me").status_code == 200


def wait_for_locks(db: Database, count: int) -> None:
    """Wait until this many requests are stopped at a database lock, so that they really overlap."""
    query = (
        "select count(*) from pg_stat_activity"
        " where datname = current_database() and wait_event_type = 'Lock'"
    )
    stop_at = time.monotonic() + 10
    while db.one(query) < count:
        assert time.monotonic() < stop_at, "The requests did not overlap"
        time.sleep(0.01)


def otp_code(secret: str, steps_ahead: int = 0) -> str:
    return code_for_step(secret, int(time.time()) // STEP_SECONDS + steps_ahead)


def error_code(answer: httpx.Response) -> str:
    return answer.json()["error"]["code"]
