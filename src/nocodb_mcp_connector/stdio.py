import os
import sys

from dotenv import load_dotenv

from .nocodb_client import NocoDBClient
from .server import create_mcp_server


def main() -> None:
    load_dotenv()

    base_url = os.environ.get("NOCODB_BASE_URL")
    token = os.environ.get("NOCODB_API_TOKEN")

    if not base_url or not token:
        print(
            "Missing required env vars. Set NOCODB_BASE_URL and NOCODB_API_TOKEN (see .env.example).",
            file=sys.stderr,
        )
        raise SystemExit(1)

    client = NocoDBClient(base_url, token)
    server = create_mcp_server(client)
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
