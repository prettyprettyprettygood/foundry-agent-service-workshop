"""List an MCP server's tools, or call one, without a model."""

import argparse
import asyncio
import json
import sys
from pathlib import Path

import httpx2 as httpx
from azure.identity import AzureCliCredential
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import voice_lab

PING = {"jsonrpc": "2.0", "id": 1, "method": "ping"}
ACCEPT = {"Accept": "application/json, text/event-stream"}


def server_url(server: str) -> str:
    """Look up a server in the project connection that the voice agent uses too."""
    if server == "inventory":
        name = "inventory-mcp"
    else:
        name = voice_lab.setting("ORDERS_CONNECTION", "Deploy the orders server first.")
    with voice_lab.project() as project:
        return project.connections.get(name).target


def token_header() -> dict[str, str]:
    """Sign in as you. Both servers accept tokens for the same audience."""
    audience = voice_lab.setting("INVENTORY_MCP_AUDIENCE").rstrip("/")
    with AzureCliCredential() as credential:
        return {"Authorization": f"Bearer {credential.get_token(f'{audience}/.default').token}"}


async def explore(url: str, headers: dict[str, str], tool: str | None, arguments: dict) -> None:
    async with (
        httpx.AsyncClient(headers=headers, timeout=60) as http,
        Client(streamable_http_client(url, http_client=http)) as client,
    ):
        if tool:
            result = await client.call_tool(tool, arguments)
        else:
            tools = (await client.list_tools()).tools
    if not tool:
        for item in tools:
            print(f"\n{item.name}: {item.description}")
            print(json.dumps(item.input_schema["properties"], indent=2))
    elif result.is_error:
        raise SystemExit(f"Tool error: {result.content[0].text}")
    else:
        print(json.dumps(result.structured_content, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server", help="inventory, orders, or the URL of a server on your computer")
    parser.add_argument("--tool", help="Tool to call. Leave it out to list the tools.")
    parser.add_argument("--no-token", action="store_true", help="Show what a stranger gets back.")
    parser.add_argument("arguments", nargs="*", metavar="name=value", help="Tool arguments.")
    args = parser.parse_intermixed_args()
    arguments = dict(item.split("=", 1) for item in args.arguments if "=" in item)
    if len(arguments) != len(args.arguments):
        parser.error("Write each tool argument as name=value.")

    # Your token goes only to the workshop's servers, never to a URL you type.
    known = args.server in ("inventory", "orders")
    url = server_url(args.server) if known else args.server
    headers = token_header() if known and not args.no_token else {}
    try:
        # One plain request shows a refusal, and wakes a server that has scaled to zero.
        response = httpx.post(url, headers=ACCEPT | headers, json=PING, timeout=60)
    except httpx.TransportError as error:
        raise SystemExit(f"No answer from {url}: {error}") from None
    status = f"{response.status_code} {response.reason_phrase}"
    if args.no_token:
        print(status)
        return
    if response.is_error:
        raise SystemExit(status)
    asyncio.run(explore(url, headers, args.tool, arguments))


if __name__ == "__main__":
    main()
