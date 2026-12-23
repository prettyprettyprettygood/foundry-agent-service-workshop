"""An MCP server with one tool: look up a Street Archive order."""

import base64
import json
import os
import re

import uvicorn
from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

RETURN_WINDOW_DAYS = 30
# Synthetic orders, the same three that the hosted shopping assistant uses.
ORDERS = {
    "ORD-1001": {
        "item": "Trail Daypack",
        "variant": "Forest, 25L",
        "amount_paid_usd": 69.0,
        "delivered_days_ago": 7,
    },
    "ORD-1002": {
        "item": "Summit Waterproof Hiking Boot",
        "variant": "Brown, size 9",
        "amount_paid_usd": 119.0,
        "delivered_days_ago": 45,
    },
    "ORD-1003": {
        "item": "Archive Cotton Crew Tee",
        "variant": "Ink, size M",
        "amount_paid_usd": 38.0,
        "delivered_days_ago": 12,
    },
}

mcp = MCPServer(
    "Street Archive Orders",
    instructions="Read-only order lookup. It can't change an order or issue a refund.",
)


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
def lookup_order(order_number: str) -> dict[str, object]:
    """Look up an order: the item, price paid, delivery, and days left to return it.

    Send the number in digits, such as 1001.
    """
    # The model may still send "ORD-1001" or "order 1001", so only the digits count.
    order_id = "ORD-" + re.sub(r"\D", "", order_number)
    order = ORDERS.get(order_id)
    if order is None:
        return {
            "status": "not_found",
            "message": "No order has this number. Ask the caller to repeat it slowly.",
        }
    days_left = RETURN_WINDOW_DAYS - order["delivered_days_ago"]
    return {
        "status": "found",
        "order_id": order_id,
        **order,
        "within_return_window": days_left >= 0,
        "return_days_left": max(days_left, 0),
        "requires_unused_with_tags": True,
    }


@mcp.custom_route("/health", methods=["GET"])
async def health(_request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok"})


ROLE_CLAIMS = {"roles", "http://schemas.microsoft.com/ws/2008/06/identity/claims/role"}


def caller_roles(header: bytes) -> set[str]:
    """Read the app roles that Container Apps passes on after it validates a token."""
    try:
        claims = json.loads(base64.b64decode(header))["claims"]
        return {claim["val"] for claim in claims if claim["typ"] in ROLE_CLAIMS}
    except (ValueError, KeyError, TypeError):
        return set()


class RequireRole:
    """Answer 403 unless the caller has the app role. Only /health stays open."""

    def __init__(self, app: ASGIApp, role: str) -> None:
        self.app = app
        self.role = role

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["path"] != "/health":
            header = dict(scope["headers"]).get(b"x-ms-client-principal", b"")
            if self.role not in caller_roles(header):
                await JSONResponse({"error": "forbidden"}, 403)(scope, receive, send)
                return
        await self.app(scope, receive, send)


def create_app(hosts: list[str], required_role: str | None = None) -> Starlette:
    app = mcp.streamable_http_app(
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(allowed_hosts=hosts),
    )
    if required_role:
        app.add_middleware(RequireRole, role=required_role)
    return app


if __name__ == "__main__":
    if app_name := os.environ.get("CONTAINER_APP_NAME"):
        # In Azure, the server doesn't start unless it's told which role to require.
        host = f"{app_name}.{os.environ['CONTAINER_APP_ENV_DNS_SUFFIX']}"
        app = create_app([host, f"{host}:*"], os.environ["REQUIRED_ROLE"])
        uvicorn.run(app, host="0.0.0.0", port=8080)
    else:
        uvicorn.run(create_app(["127.0.0.1:*", "localhost:*"]), host="127.0.0.1", port=8080)
