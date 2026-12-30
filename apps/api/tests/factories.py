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


def otp_code(secret: str, steps_ahead: int = 0) -> str:
    return code_for_step(secret, int(time.time()) // STEP_SECONDS + steps_ahead)


def error_code(answer: httpx.Response) -> str:
    return answer.json()["error"]["code"]
