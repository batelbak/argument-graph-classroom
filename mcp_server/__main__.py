"""Entry point: `uv run python -m mcp_server` (stdio)."""

import sys

from mcp_server.config import ConfigError, load
from mcp_server.tools import build_server


def main() -> int:
    try:
        config = load()
    except ConfigError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    build_server(config).run()  # does not log in at start; the first tool call does
    return 0


if __name__ == "__main__":
    sys.exit(main())
