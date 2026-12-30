"""Login times and limits."""

from dataclasses import dataclass
from datetime import timedelta

from shared.constants.roles import Role


@dataclass(frozen=True)
class LoginTimes:
    idle: timedelta  # logged out after no use
    longest: timedelta  # logged out even when in use


LOGIN_TIMES = {
    Role.ADMIN: LoginTimes(idle=timedelta(hours=1), longest=timedelta(hours=12)),
    Role.STAFF: LoginTimes(idle=timedelta(hours=8), longest=timedelta(days=7)),
}
ACCESS_TOKEN_LIFETIME = timedelta(minutes=15)
CHALLENGE_LIFETIME = timedelta(minutes=5)
REUSE_ALLOWANCE = timedelta(seconds=10)  # two open tabs may refresh at the same moment

MAX_WRONG_TRIES = 5
LOCK_TIME = timedelta(minutes=15)

MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128
RECOVERY_CODE_COUNT = 10
