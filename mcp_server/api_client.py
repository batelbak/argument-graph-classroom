"""One HTTP client per demo account: CSRF, login, 5 second timeout, error translation (design section 6)."""

import httpx

from mcp_server.config import Account

TIMEOUT = 5.0  # A-17


class ToolFailure(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message


class ApiClient:
    def __init__(self, base_url: str, account: Account, transport: httpx.BaseTransport | None = None) -> None:
        self.account = account
        self.http = httpx.Client(base_url=base_url, timeout=TIMEOUT, transport=transport)
        self.logged_in = False

    def _send(self, method: str, path: str, json: dict | None = None) -> httpx.Response:
        try:
            return self.http.request(
                method, path, json=json, headers={"X-CSRF-Token": self.http.cookies.get("db_csrf", "")}
            )
        except httpx.TimeoutException:
            raise ToolFailure("API_TIMEOUT", "The DebateBoard API did not answer within 5 seconds.") from None
        except httpx.TransportError:
            raise ToolFailure("API_UNREACHABLE", "The DebateBoard API is not reachable.") from None

    def login(self) -> None:
        self._send("GET", "/api/csrf")
        r = self._send(
            "POST", "/api/auth/login", {"email": self.account.email, "password": self.account.password}
        )
        if r.status_code != 200:
            raise ToolFailure("AUTH_FAILED", f"Login of the {self.account.role} demo account failed.")
        self.logged_in = True

    def call(self, method: str, path: str, json: dict | None = None) -> dict:
        if not self.logged_in:
            self.login()
        r = self._send(method, path, json)
        if r.status_code == 401:  # session expired: log in again once
            self.login()
            r = self._send(method, path, json)
        if r.status_code >= 400:
            try:
                err = r.json()["error"]
                raise ToolFailure(str(err["code"]), str(err["message"]))
            except (ValueError, KeyError, TypeError):
                raise ToolFailure("API_ERROR", f"The API answered with HTTP {r.status_code}.") from None
        return r.json() if r.content else {}
