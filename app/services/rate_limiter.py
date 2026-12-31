"""In-memory rate limits (D-14, REQ-AUTH-6, REQ-AUTH-11). No IP address is ever stored on disk."""

import threading
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.services.clock import Clock
from app.services.errors import AppError

WINDOW = timedelta(minutes=15)
LOGIN_FAILURES = 5
REGISTER_LIMIT = 10


@dataclass
class _Counter:
    window_start: datetime
    count: int = 0
    locked_until: datetime | None = None


def _too_many() -> AppError:
    return AppError("TOO_MANY_ATTEMPTS", 429, "Too many attempts. Try again in 15 minutes.")


class RateLimiter:
    def __init__(self, clock: Clock) -> None:
        self.clock = clock
        self._lock = threading.Lock()
        self._login: dict[str, _Counter] = {}
        self._register: dict[str, _Counter] = {}

    def check_login(self, email: str) -> None:
        with self._lock:
            c = self._login.get(email)
            if c and c.locked_until and self.clock.now() < c.locked_until:
                raise _too_many()

    def record_login_failure(self, email: str) -> None:
        now = self.clock.now()
        with self._lock:
            c = self._login.get(email)
            if c is None or now - c.window_start >= WINDOW or (c.locked_until and now >= c.locked_until):
                c = self._login[email] = _Counter(now)
            c.count += 1
            if c.count >= LOGIN_FAILURES:
                c.locked_until = now + WINDOW

    def clear_login(self, email: str) -> None:
        with self._lock:
            self._login.pop(email, None)

    def hit_register(self, client: str) -> None:
        now = self.clock.now()
        with self._lock:
            c = self._register.get(client)
            if c is None or now - c.window_start >= WINDOW:
                c = self._register[client] = _Counter(now)
            c.count += 1
            if c.count > REGISTER_LIMIT:
                raise _too_many()
