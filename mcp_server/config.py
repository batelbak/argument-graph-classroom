"""Settings from the process environment only, no .env file (REQ-MCP-3, REQ-MCP-12)."""

import os
from dataclasses import dataclass

REQUIRED = [
    "DEBATEBOARD_API_URL",
    "MCP_OWNER_EMAIL",
    "MCP_OWNER_PASSWORD",
    "MCP_PRO_EMAIL",
    "MCP_PRO_PASSWORD",
    "MCP_CON_EMAIL",
    "MCP_CON_PASSWORD",
]


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Account:
    role: str  # OWNER, PRO or CON
    email: str
    password: str


@dataclass(frozen=True)
class McpConfig:
    api_url: str
    accounts: dict[str, Account]
    call_log: str


def load(env: dict[str, str] | None = None) -> McpConfig:
    env = dict(os.environ) if env is None else env
    if env.get("APP_ENV") != "dev":
        raise ConfigError("The MCP server runs only with APP_ENV=dev (REQ-MCP-4).")
    for name in REQUIRED:
        if not env.get(name):
            raise ConfigError(f"Missing environment variable: {name}")  # names the variable, never a value
    accounts = {
        role: Account(role, env[f"MCP_{role}_EMAIL"], env[f"MCP_{role}_PASSWORD"])
        for role in ("OWNER", "PRO", "CON")
    }
    return McpConfig(
        env["DEBATEBOARD_API_URL"].rstrip("/"), accounts, env.get("MCP_CALL_LOG", "logs/mcp_calls.log")
    )
