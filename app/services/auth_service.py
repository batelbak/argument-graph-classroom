"""Registration, login, sessions (auth-and-debates/design.md 4.1)."""

import hashlib
import secrets
from dataclasses import dataclass
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.db import Database
from app.repositories import sessions as session_repo
from app.repositories import users as user_repo
from app.repositories.users import User
from app.services.clock import Clock
from app.services.errors import AppError, validation
from app.services.rate_limiter import RateLimiter

IDLE_TIMEOUT = timedelta(minutes=60)
_hasher = PasswordHasher()
_DUMMY_HASH = _hasher.hash("not-a-real-password")


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def normalize_email(email: str) -> str:
    return email.strip().lower()  # REQ-AUTH-10


@dataclass(frozen=True)
class LoginResult:
    user: User
    session_token: str


class AuthService:
    def __init__(self, db: Database, clock: Clock, limiter: RateLimiter) -> None:
        self.db, self.clock, self.limiter = db, clock, limiter

    def register(self, display_name: str, email: str, password: str, role: str) -> User:
        email = normalize_email(email)
        with self.db.write() as conn:
            if user_repo.by_email(conn, email):
                raise validation(["email"])  # already registered (REQ-AUTH-2)
            return user_repo.create(
                conn, display_name.strip(), email, _hasher.hash(password), role, self.clock.now()
            )

    def login(self, email: str, password: str) -> LoginResult:
        email = normalize_email(email)
        with self.db.read() as conn:
            found = user_repo.by_email(conn, email)
        stored = found[1] if found else _DUMMY_HASH  # same work for an unknown email (REQ-AUTH-5)
        try:
            ok = _hasher.verify(stored, password) and found is not None
        except (VerificationError, InvalidHashError):
            ok = False
        if not ok:
            self.limiter.record_login_failure(email)
            raise AppError("INVALID_CREDENTIALS", 401, "Email or password is wrong.")
        self.limiter.clear_login(email)
        token = secrets.token_urlsafe(32)
        with self.db.write() as conn:
            session_repo.create(conn, _token_hash(token), found[0].id, self.clock.now())
        return LoginResult(found[0], token)

    def logout(self, token: str | None) -> None:
        if token:
            with self.db.write() as conn:
                session_repo.remove(conn, _token_hash(token))

    def authenticate(self, token: str | None) -> User | None:
        """None when there is no valid session; updates last_seen_at on every request (REQ-AUTH-8)."""
        if not token:
            return None
        h = _token_hash(token)
        now = self.clock.now()
        with self.db.write() as conn:
            row = session_repo.get(conn, h)
            if row is None:
                return None
            if now - row.last_seen_at >= IDLE_TIMEOUT:
                session_repo.remove(conn, h)
                return None
            session_repo.touch(conn, h, now)
            return user_repo.by_id(conn, row.user_id)
