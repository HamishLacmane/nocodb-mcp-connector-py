import hmac
import os

import uvicorn
from dotenv import load_dotenv
from mcp.server.transport_security import TransportSecuritySettings
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, PlainTextResponse, Response

from .nocodb_client import NocoDBClient
from .server import create_mcp_server


def _json_rpc_error(status: int, code: int, message: str) -> JSONResponse:
    return JSONResponse(
        {"jsonrpc": "2.0", "error": {"code": code, "message": message}, "id": None}, status_code=status
    )


class BearerAuthMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, token: str):
        super().__init__(app)
        self._expected = f"Bearer {token}".encode()

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path == "/health":
            return await call_next(request)
        provided = request.headers.get("authorization", "").encode()
        if len(provided) != len(self._expected) or not hmac.compare_digest(provided, self._expected):
            return _json_rpc_error(401, -32001, "Unauthorized")
        return await call_next(request)


def main() -> None:
    load_dotenv()

    base_url = os.environ.get("NOCODB_BASE_URL")
    nocodb_token = os.environ.get("NOCODB_API_TOKEN")
    auth_token = os.environ.get("MCP_AUTH_TOKEN")

    if not base_url or not nocodb_token:
        raise SystemExit(
            "Missing required env vars. Set NOCODB_BASE_URL and NOCODB_API_TOKEN (see .env.example)."
        )

    if not auth_token:
        raise SystemExit(
            "Missing required env var MCP_AUTH_TOKEN. This server is reachable over the public "
            "internet, so it must be protected by a shared secret. Set MCP_AUTH_TOKEN to a long "
            "random string, then configure claude.ai's custom connector to send the same value "
            'as an "Authorization: Bearer <token>" request header.'
        )

    client = NocoDBClient(base_url, nocodb_token)
    mcp = create_mcp_server(client)

    @mcp.custom_route("/health", methods=["GET"])
    async def health(request: Request) -> Response:
        return PlainTextResponse("ok")

    host = "0.0.0.0"
    port = int(os.environ.get("PORT", "3000"))

    allowed_hosts_env = os.environ.get("ALLOWED_HOSTS")
    transport_security = (
        TransportSecuritySettings(allowed_hosts=[h.strip() for h in allowed_hosts_env.split(",")])
        if allowed_hosts_env
        else None
    )

    app = mcp.streamable_http_app(
        streamable_http_path="/mcp",
        stateless_http=True,
        host=host,
        transport_security=transport_security,
    )
    app.add_middleware(BearerAuthMiddleware, token=auth_token)

    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
