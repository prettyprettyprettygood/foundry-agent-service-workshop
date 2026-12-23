import asyncio
import base64
import json
import socket
import unittest

import httpx2 as httpx
import uvicorn
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

import server

ROLE = "Inventory.Read"
PING = {"jsonrpc": "2.0", "id": 1, "method": "ping"}
HEADERS = {"Accept": "application/json, text/event-stream"}


def principal(*roles: str) -> dict[str, str]:
    claims = [{"typ": "name", "val": "Ada"}, *({"typ": "roles", "val": role} for role in roles)]
    value = base64.b64encode(json.dumps({"claims": claims}).encode()).decode()
    return {"X-MS-CLIENT-PRINCIPAL": value}


class LookupTests(unittest.IsolatedAsyncioTestCase):
    async def lookup(self, order_number: str) -> dict:
        async with Client(server.mcp) as client:
            result = await client.call_tool("lookup_order", {"order_number": order_number})
        self.assertFalse(result.is_error)
        return result.structured_content

    async def test_finds_an_order_however_the_model_writes_the_number(self) -> None:
        for number in ("ORD-1001", "ord 1001", "1001", "O R D 1 0 0 1", "order 1001"):
            with self.subTest(number):
                order = await self.lookup(number)
                self.assertEqual(order["order_id"], "ORD-1001")
                self.assertEqual(order["item"], "Trail Daypack")
                self.assertEqual(order["return_days_left"], 23)

    async def test_an_old_order_is_outside_the_return_window(self) -> None:
        order = await self.lookup("1002")
        self.assertFalse(order["within_return_window"])
        self.assertEqual(order["return_days_left"], 0)

    async def test_an_unknown_number_never_returns_another_order(self) -> None:
        for spoken in ("", "none", "9999", "10011", "100"):
            with self.subTest(spoken):
                order = await self.lookup(spoken)
                self.assertEqual(set(order), {"status", "message"})
                self.assertEqual(order["status"], "not_found")


class HttpTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        listener = socket.socket()
        self.addCleanup(listener.close)
        listener.bind(("127.0.0.1", 0))
        self.url = f"http://127.0.0.1:{listener.getsockname()[1]}"
        app = server.create_app(["127.0.0.1:*"], ROLE)
        self.server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        self.task = asyncio.create_task(self.server.serve([listener]))
        async with asyncio.timeout(10):
            while not self.server.started:
                await asyncio.sleep(0.01)

    async def asyncTearDown(self) -> None:
        self.server.should_exit = True
        await self.task

    async def test_only_callers_with_the_role_reach_the_tools(self) -> None:
        async with httpx.AsyncClient(headers=HEADERS) as client:
            broken = {"X-MS-CLIENT-PRINCIPAL": "%%"}
            for headers in ({}, principal(), principal("Orders.Write"), broken):
                with self.subTest(headers):
                    response = await client.post(f"{self.url}/mcp", json=PING, headers=headers)
                    self.assertEqual(response.status_code, 403)
            health = await client.get(f"{self.url}/health")
            self.assertEqual(health.json(), {"status": "ok"})

        async with httpx.AsyncClient(headers=principal(ROLE)) as http:
            transport = streamable_http_client(f"{self.url}/mcp", http_client=http)
            async with Client(transport) as client:
                result = await client.call_tool("lookup_order", {"order_number": "1003"})
        self.assertEqual(result.structured_content["item"], "Archive Cotton Crew Tee")

    async def test_requests_for_another_host_are_refused(self) -> None:
        async with httpx.AsyncClient(headers=HEADERS | principal(ROLE)) as client:
            response = await client.post(
                f"{self.url}/mcp", json=PING, headers={"Host": "attacker.example"}
            )
        self.assertEqual(response.status_code, 421)


if __name__ == "__main__":
    unittest.main()
