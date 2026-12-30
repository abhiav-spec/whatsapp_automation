"""admin, staff. Each role has its own portal with the same name."""

from enum import StrEnum


class Role(StrEnum):
    ADMIN = "admin"
    STAFF = "staff"
