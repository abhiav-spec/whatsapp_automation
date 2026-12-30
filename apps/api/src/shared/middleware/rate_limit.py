"""Limits how often something can be tried.

Counts are kept in memory, so they work for one API process and reset when it restarts.
Account locks are in the database and do not have this limit.
"""

from collections import deque
from ipaddress import IPv6Address, ip_address, ip_network
from time import monotonic

from fastapi import Request

from shared.errors.app_errors import TooManyRequests


class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = {}
        self._next_cleanup = 0.0

    def check(self, key: str, limit: int, seconds: int) -> None:
        now = monotonic()
        if now >= self._next_cleanup:
            self._hits = {k: hits for k, hits in self._hits.items() if hits and hits[-1] > now - 3600}
            self._next_cleanup = now + 300
        hits = self._hits.setdefault(key, deque())
        while hits and hits[0] <= now - seconds:
            hits.popleft()
        if len(hits) >= limit:
            raise TooManyRequests
        hits.append(now)


def client_ip(request: Request) -> str | None:
    try:
        return str(ip_address(request.client.host)) if request.client else None
    except ValueError:
        return None


def _network(request: Request) -> str:
    ip = client_ip(request)
    if ip and isinstance(ip_address(ip), IPv6Address):
        return str(ip_network(f"{ip}/64", strict=False))  # one IPv6 user can hold a whole /64
    return ip or "unknown"


def limit_by_address(name: str, limit: int, seconds: int):
    def check(request: Request) -> None:
        request.app.state.rate_limiter.check(f"{name}:{_network(request)}", limit, seconds)

    return check
