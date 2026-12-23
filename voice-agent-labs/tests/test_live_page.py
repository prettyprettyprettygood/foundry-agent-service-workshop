"""Checks of the GPT-Live page's server that need no Azure and no microphone."""

import asyncio
import os
import sys
import unittest
from collections.abc import AsyncIterator
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from aiohttp import WSServerHandshakeError, web
from aiohttp.test_utils import TestClient, TestServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "03-gpt-live" / "web-page"))
import hosted_agent
import server


class Reply:
    """What the hosted agent streams back."""

    def __init__(self, *pieces: str, needs_approval: bool = False) -> None:
        self.pieces = pieces
        self.needs_approval = needs_approval

    async def __aenter__(self) -> "Reply":
        return self

    async def __aexit__(self, *_: object) -> None:
        pass

    async def __aiter__(self) -> AsyncIterator[SimpleNamespace]:
        for piece in self.pieces:
            yield SimpleNamespace(type="response.output_text.delta", delta=piece)
        done = SimpleNamespace(id="resp_1", output_text="".join(self.pieces))
        yield SimpleNamespace(type="response.output_text.done")
        if self.needs_approval:
            item = SimpleNamespace(type="mcp_approval_request")
            yield SimpleNamespace(type="response.output_item.added", item=item)
        yield SimpleNamespace(type="response.completed", response=done)


class HandOffTests(unittest.IsolatedAsyncioTestCase):
    """Play out a call, and check what the hosted agent is asked and what the caller hears."""

    async def asyncSetUp(self) -> None:
        self.requests = []
        self.replies = []  # What the hosted agent does with each request
        self.spoken = []
        self.shown = []
        for name, seconds in (("QUIET", 0.05), ("LONGEST_WAIT", 0.5)):
            patch = mock.patch.object(hosted_agent, name, seconds)
            patch.start()
            self.addCleanup(patch.stop)
        commentary = SimpleNamespace(append=self.speak)
        self.agent = hosted_agent.HostedAgent(
            project=SimpleNamespace(agents=SimpleNamespace(get=self.get_agent)),
            client=SimpleNamespace(responses=SimpleNamespace(create=self.create)),
            name="shopping-assistant-4242",
            voice=SimpleNamespace(session=SimpleNamespace(commentary=commentary)),
            show=self.show,
        )
        self.addAsyncCleanup(self.agent.close)

    async def get_agent(self, _name: str) -> None:
        raise hosted_agent.AzureError("No sandbox could be started early.")

    async def create(self, **request: object) -> Reply:
        self.requests.append(request)
        reply = self.replies.pop(0)
        if isinstance(reply, asyncio.Event):
            await reply.wait()
        if isinstance(reply, Exception):
            raise reply
        return reply

    async def speak(self, delegation_id: str, content: str) -> None:
        self.spoken.append((delegation_id, content))

    async def show(self, kind: str, **details: object) -> None:
        self.shown.append((kind, details.get("id"), details.get("status")))

    def asked(self) -> list[str]:
        return [request["input"][-1]["content"] for request in self.requests]

    async def test_talking_at_once_does_not_split_an_order_number(self) -> None:
        self.agent.heard("Caller", "What's in order one zero", 1000, 2600)
        self.agent.heard("Assistant", " Mm-hmm.", 2500, 2900)
        self.agent.heard("Caller", " zero one?", 2700, 3400)
        self.assertEqual(self.agent.request(), "Caller: What's in order one zero zero one?")

    async def test_a_new_sentence_gets_its_space(self) -> None:
        self.agent.heard("Assistant", "Let me check that order.", 1000, 2000)
        self.agent.heard("Assistant", "You bought a daypack.", 2100, 3000)
        self.agent.heard("Assistant", " It's green.", 3000, 3500)
        self.agent.heard("Caller", "Thanks.", 4000, 4500)
        self.assertEqual(
            self.agent.request(),
            "Assistant: Let me check that order. You bought a daypack. It's green.\n"
            "Caller: Thanks.",
        )

    async def test_a_hand_off_waits_for_words_that_arrive_after_it(self) -> None:
        self.replies = [Reply("It was a daypack.")]
        self.agent.hand_off("d1")
        await asyncio.sleep(0.1)
        self.agent.heard("Caller", "What's in order", 1000, 1800)
        await asyncio.sleep(0.03)
        self.agent.heard("Caller", " one zero zero one?", 1800, 2600)
        await self.agent.work
        self.assertEqual(self.asked(), ["Caller: What's in order one zero zero one?"])

    async def test_a_change_of_mind_replaces_the_request_and_keeps_its_words(self) -> None:
        self.replies = [asyncio.Event(), Reply("It was boots.")]
        self.agent.heard("Caller", "Check order one zero zero one.", 1000, 2600)
        self.agent.hand_off("d1")
        await asyncio.sleep(0.2)
        self.agent.heard("Caller", " No, one zero zero two.", 3000, 4200)
        self.agent.hand_off("d2")
        await self.agent.work
        self.assertEqual(
            self.asked()[1],
            "Caller: Check order one zero zero one.\nCaller: No, one zero zero two.",
        )
        self.assertEqual(self.spoken, [("d2", "It was boots.")])
        self.assertIn(("done", "d1", "cancelled"), self.shown)

    async def test_yes_please_after_a_failure_still_says_what_to_check(self) -> None:
        self.replies = [ConnectionError("The agent is down."), Reply("It was a daypack.")]
        self.agent.heard("Caller", "What's in order one zero zero one?", 1000, 2600)
        self.agent.hand_off("d1")
        await self.agent.work
        self.assertIn("try again?", self.spoken[0][1])
        self.agent.heard("Caller", "Yes please.", 6000, 6500)
        self.agent.hand_off("d2")
        await self.agent.work
        self.assertEqual(
            self.asked()[1], "Caller: What's in order one zero zero one?\nCaller: Yes please."
        )

    async def test_a_question_that_needs_an_approval_is_not_answered(self) -> None:
        self.replies = [Reply("Let me search.", needs_approval=True), Reply("It is.")]
        for delegation_id in ("d1", "d2"):
            self.agent.heard("Caller", "Is it waterproof?", 1000, 2600)
            self.agent.hand_off(delegation_id)
            await self.agent.work
        self.assertIn(("done", "d1", "failed"), self.shown)
        self.assertIn("couldn't check", self.spoken[1][1])
        # The paused answer isn't one that the conversation can continue from.
        self.assertIs(self.requests[1]["previous_response_id"], hosted_agent.omit)

    async def test_a_follow_up_continues_the_conversation_without_the_briefing(self) -> None:
        self.replies = [Reply("It was a day", "pack. It cost $69."), Reply("Yes, you can.")]
        self.agent.heard("Caller", "What's in order one zero zero one?", 1000, 2600)
        self.agent.hand_off("d1")
        await self.agent.work
        self.agent.heard("Caller", "Can I return it?", 6000, 7000)
        self.agent.hand_off("d2")
        await self.agent.work

        first, second = self.requests
        self.assertEqual([message["role"] for message in first["input"]], ["developer", "user"])
        self.assertEqual([message["role"] for message in second["input"]], ["user"])
        self.assertEqual(second["previous_response_id"], "resp_1")
        self.assertEqual(self.asked()[1], "Caller: Can I return it?")
        # The caller hears the first sentence without waiting for the second.
        self.assertEqual(self.spoken[:2], [("d1", "It was a daypack."), ("d1", "It cost $69.")])


class Voice:
    """A GPT-Live session that starts at once, and closes when it's asked to."""

    def __init__(self) -> None:
        self.closed = asyncio.Event()
        self.events = asyncio.Queue()
        self.events.put_nowait({"type": "session.started"})
        self.session = SimpleNamespace(close=self.close_session)
        self.recv = self.events.get

    async def __aenter__(self) -> "Voice":
        return self

    async def __aexit__(self, *_: object) -> None:
        pass

    async def __aiter__(self) -> AsyncIterator[dict]:
        while True:
            yield await self.events.get()

    def report(self, delegation_id: str, event: dict) -> None:
        """Say what the prompt agent is doing."""
        self.events.put_nowait(
            {"type": "response.event", "delegation_id": delegation_id, "event": event}
        )

    async def close_session(self) -> None:
        self.closed.set()
        end = {"type": "session.closed", "reason": "close_requested", "usage": {"seconds": 3}}
        self.events.put_nowait(end)


class CallTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        settings = {"LAB_ID": "4242", "FOUNDRY_PROJECT_ENDPOINT": "https://foundry.example"}
        for patch in (
            mock.patch.dict(os.environ, settings),
            mock.patch.object(server.voice_lab, "azd_value", lambda *_: ""),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        self.voice = Voice()
        self.connect = mock.Mock(return_value=self.voice)
        live = SimpleNamespace(connect=self.connect)
        calls = server.CallServer()
        calls.sign_in = self.sign_in
        calls.project = SimpleNamespace(
            agents=SimpleNamespace(get=mock.AsyncMock()),
            beta=SimpleNamespace(voice_agents=SimpleNamespace(live=live)),
        )
        address = f"127.0.0.1:{server.PORT}"
        self.page = f"http://{address}"
        app = TestServer(server.create_app(calls))
        self.browser = TestClient(app, headers={"Host": address})
        await self.browser.start_server()
        self.addAsyncCleanup(self.browser.close)

    async def sign_in(self, _app: web.Application) -> AsyncIterator[None]:
        yield

    async def test_another_website_cannot_start_a_call(self) -> None:
        for origin in ("https://example.com", f"{self.page}.example.com", None):
            with self.subTest(origin), self.assertRaises(WSServerHandshakeError) as refused:
                await self.browser.ws_connect("/call?agent=prompt", origin=origin)
            self.assertEqual(refused.exception.status, 403)
        self.connect.assert_not_called()

    async def test_a_website_that_points_its_name_at_this_computer_sees_nothing(self) -> None:
        for path in ("/", "/agents", "/call?agent=prompt"):
            with self.subTest(path):
                website = {"Host": f"example.com:{server.PORT}"}
                reply = await self.browser.get(path, headers=website)
                self.assertEqual(reply.status, 403)
        reply = await self.browser.get("/agents")
        self.assertEqual(await reply.json(), ["prompt"])

    async def test_the_page_shows_what_a_prompt_agent_does(self) -> None:
        for item in ({"type": "mcp_list_tools"}, {"type": "mcp_call", "name": "get_stock"}):
            self.voice.report("d1", {"type": "response.output_item.done", "item": item})
        self.voice.report(
            "d1", {"type": "response.output_text.delta", "delta": "[commentary] Yes."}
        )
        tab = await self.browser.ws_connect("/call?agent=prompt", origin=self.page)
        seen = [await tab.receive_json(timeout=5) for _ in range(3)]
        self.assertEqual(
            seen[1:],
            [
                {"type": "tool", "id": "d1", "name": "get_stock"},
                {"type": "answer", "id": "d1", "text": "[commentary] Yes."},
            ],
        )

    async def test_progress_without_a_handoff_id_does_not_end_the_call(self) -> None:
        self.voice.events.put_nowait(
            {"type": "response.event", "event": {"type": "response.output_text.delta", "delta": ""}}
        )
        self.voice.report("d1", {"type": "response.output_text.delta", "delta": "Yes."})
        tab = await self.browser.ws_connect("/call?agent=prompt", origin=self.page)
        seen = [await tab.receive_json(timeout=5) for _ in range(3)]
        self.assertEqual(seen[-1], {"type": "answer", "id": "d1", "text": "Yes."})

    async def test_closing_the_tab_ends_the_session(self) -> None:
        tab = await self.browser.ws_connect("/call?agent=prompt", origin=self.page)
        self.assertEqual(await tab.receive_json(), {"type": "ready"})
        await tab.close()
        await asyncio.wait_for(self.voice.closed.wait(), 5)

    async def test_a_forgotten_call_ends_by_itself(self) -> None:
        with mock.patch.object(server, "LONGEST_CALL", 0.1):
            tab = await self.browser.ws_connect("/call?agent=prompt", origin=self.page)
            seen = [(await tab.receive_json(timeout=5))["type"] for _ in range(3)]
        self.assertEqual(seen, ["ready", "error", "ended"])


if __name__ == "__main__":
    unittest.main()
