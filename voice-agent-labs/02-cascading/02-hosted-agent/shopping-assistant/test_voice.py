import asyncio
import json
import os
import unittest
from datetime import UTC, datetime
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from azure.ai.agentserver.invocations.voice import (
    InputTextPart,
    ResponseCreated,
    ResponseDone,
    ResponseNone,
    ResponseOutputTextDelta,
    ResponseOutputTextDone,
    SessionTermination,
)
from langchain.agents import create_agent
from langchain_azure_ai.agents.hosting import ResponsesHostServer
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessageChunk
from langchain_core.outputs import ChatGenerationChunk, ChatResult
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from starlette.testclient import TestClient, WebSocketDenialResponse

from access import serve
from main import SPOKEN_PROMPT, SYSTEM_PROMPT, ShoppingHost, build_agent
from voice import APOLOGY, Call, answer_calls

GREETING = "Hi, how can I help?"


def use(name, **args):
    return {"name": name, "args": json.dumps(args), "id": f"call_{name}", "index": 0}


class ScriptedModel(BaseChatModel):
    """Streams each reply piece by piece. An event in a reply is a pause that the test controls."""

    replies: list
    asked: list = []

    @property
    def _llm_type(self):
        return "scripted"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, *args, **kwargs) -> ChatResult:
        raise AssertionError("Voice replies must stream.")

    async def _astream(self, messages, *args, **kwargs):
        self.asked.append([(message.type, message.text) for message in messages])
        for piece in self.replies.pop(0):
            if isinstance(piece, asyncio.Event):
                await piece.wait()
            elif isinstance(piece, dict):
                chunk = AIMessageChunk("", tool_call_chunks=[piece])
                yield ChatGenerationChunk(message=chunk)
            else:
                yield ChatGenerationChunk(message=AIMessageChunk(piece))


class FakeSession:
    termination = None

    def __init__(self):
        self.sent = []

    async def send(self, message):
        self.sent.append(message)

    def spoken(self):
        return [event.text for event in self.sent if isinstance(event, ResponseOutputTextDone)]

    def latest(self, kind):
        return [event for event in self.sent if isinstance(event, kind)][-1]


class CallTests(unittest.IsolatedAsyncioTestCase):
    def start_call(self, *replies, tools=None):
        self.model = ScriptedModel(replies=list(replies), asked=[])
        self.session = FakeSession()
        agent = (
            create_agent(self.model, tools, system_prompt=SPOKEN_PROMPT)
            if tools
            else build_agent(self.model, SPOKEN_PROMPT)
        )
        self.call = Call(agent, self.session, GREETING)
        return self.call

    def hear(self, text, item_id="in_1"):
        self.call.hear(SimpleNamespace(item_id=item_id, content=[InputTextPart(text=text)]))

    def interrupt(self, heard):
        response_id = self.session.latest(ResponseCreated).response_id
        self.call.interrupted(SimpleNamespace(response_id=response_id, heard_text=heard))

    async def until(self, condition):
        async with asyncio.timeout(5):
            while not condition():
                await asyncio.sleep(0.001)

    async def quiet(self):
        await self.until(lambda: self.call.reply_task is None)

    async def test_fills_the_silence_then_answers_and_remembers_only_the_answer(self):
        self.start_call(
            [use("lookup_order", order_id="O R D 1 0 0 1")],
            ["That's the ", "Trail Daypack."],
            ["Thirty days."],
        )
        self.hear("What's in order 1001?")
        await self.quiet()

        filler, answer = self.session.spoken()
        self.assertEqual(answer, "That's the Trail Daypack.")
        self.assertEqual(
            [type(event) for event in self.session.sent],
            [
                ResponseCreated,
                ResponseOutputTextDone,
                ResponseOutputTextDelta,
                ResponseOutputTextDelta,
                ResponseOutputTextDone,
                ResponseDone,
            ],
        )
        self.assertEqual(self.session.sent[0].in_reply_to, ("in_1",))

        self.hear("How long do I have to return it?", "in_2")
        await self.quiet()
        conversation = self.model.asked[-1]
        self.assertEqual(conversation[1], ("ai", GREETING))
        self.assertIn('"status": "found"', dict(conversation)["tool"])
        self.assertEqual(conversation[-2], ("ai", "That's the Trail Daypack."))
        self.assertNotIn(filler, [text for _, text in conversation])

    async def test_an_interruption_ends_the_reply_and_keeps_only_what_was_heard(self):
        self.start_call(
            [use("lookup_order", order_id="1001")],
            ["It arrived ", asyncio.Event(), "seven days ago."],
            ["Sure."],
        )
        self.hear("When did order 1001 arrive?")
        await self.until(lambda: len(self.session.sent) == 3)

        [filler] = self.session.spoken()
        self.interrupt(f"{filler} It arr")
        await self.quiet()
        self.assertEqual(len(self.session.sent), 3)

        self.hear("Never mind.", "in_2")
        await self.quiet()
        self.assertEqual(self.model.asked[-1][-2:], [("ai", "It arr"), ("human", "Never mind.")])
        self.assertEqual(self.session.spoken(), [filler, "Sure."])

    async def test_talking_over_the_greeting_does_not_stop_the_answer(self):
        pause = asyncio.Event()
        self.start_call(["It arrived ", pause, "seven days ago."])
        self.hear("When did it arrive?")
        await self.until(lambda: len(self.session.sent) == 2)

        self.call.interrupted(SimpleNamespace(response_id="resp_greeting", heard_text="Hi, how"))
        pause.set()
        await self.quiet()
        self.assertEqual(self.session.spoken(), ["It arrived seven days ago."])

    async def test_an_interruption_counts_after_the_text_is_sent(self):
        self.start_call(["It arrived seven days ago."], ["Sure."])
        self.hear("When did it arrive?")
        await self.quiet()

        self.interrupt("It arrived")
        self.hear("Never mind.", "in_2")
        await self.quiet()
        self.assertEqual(self.model.asked[-1][-2], ("ai", "It arrived"))

    async def test_a_running_tool_finishes_and_its_result_is_kept(self):
        started, finish, runs = asyncio.Event(), asyncio.Event(), []

        @tool
        async def create_return() -> str:
            """Prepare a return."""
            started.set()
            await finish.wait()
            runs.append("prepared")
            return "RET-1001 prepared"

        self.start_call([use("create_return")], ["It's ready."], tools=[create_return])
        self.hear("Yes, prepare it.")
        await started.wait()
        sent = len(self.session.sent)
        self.interrupt(self.session.spoken()[0])
        self.hear("Is it done?", "in_2")
        finish.set()
        await self.quiet()

        self.assertEqual(runs, ["prepared"])
        self.assertEqual(
            self.model.asked[-1][-2:], [("tool", "RET-1001 prepared"), ("human", "Is it done?")]
        )
        self.assertIsInstance(self.session.sent[sent], ResponseCreated)
        self.assertEqual(self.session.spoken()[1:], ["It's ready."])

    async def test_answers_everything_at_once_if_the_caller_keeps_talking(self):
        self.start_call([asyncio.Event()], ["Both are in stock."])
        self.hear("Do you have boots?")
        await self.until(lambda: self.model.asked)
        self.hear("And a daypack?", "in_2")
        await self.quiet()

        self.assertEqual(self.session.latest(ResponseCreated).in_reply_to, ("in_1", "in_2"))
        self.assertEqual(
            self.model.asked[-1][-2:],
            [("human", "Do you have boots?"), ("human", "And a daypack?")],
        )
        self.assertEqual(self.session.spoken(), ["Both are in stock."])

    async def test_apologizes_when_a_tool_breaks_and_the_call_goes_on(self):
        @tool
        def lookup_order() -> str:
            """Look up an order."""
            raise ConnectionError("The order service is down.")

        self.start_call([use("lookup_order")], ["Still here."], tools=[lookup_order])
        with self.assertLogs("voice", "ERROR"):
            self.hear("Where's my order?")
            await self.quiet()
        self.assertEqual(self.session.spoken()[1:], [APOLOGY])
        self.assertIsInstance(self.session.sent[-1], ResponseDone)

        self.hear("Hello?", "in_2")
        await self.quiet()
        self.assertEqual(self.session.spoken()[-1], "Still here.")

    async def test_stops_when_the_voice_service_gives_up_waiting(self):
        self.start_call([asyncio.Event()], ["I'm here."])
        self.hear("Hello?")
        await self.until(lambda: self.model.asked)
        self.call.timed_out(SimpleNamespace(response_id=None, item_ids=("in_1",)))
        await self.quiet()
        self.assertEqual(self.session.sent, [])

        self.hear("Are you there?", "in_2")
        await self.quiet()
        self.assertEqual(self.session.latest(ResponseCreated).in_reply_to, ("in_2",))

    async def test_tells_the_voice_service_when_there_is_nothing_to_say(self):
        self.start_call([""])
        self.hear("Hm.")
        await self.quiet()
        self.assertEqual([type(event) for event in self.session.sent], [ResponseNone])
        self.assertEqual(self.session.sent[0].in_reply_to, ("in_1",))

    async def test_a_dropped_call_ends_quietly(self):
        self.start_call(["Hello", " there."])

        async def drop(message):
            self.session.termination = SessionTermination.TRANSPORT_ERROR
            raise ConnectionError

        self.session.send = drop
        with self.assertNoLogs("voice"):
            self.hear("Hello?")
            await self.quiet()


class HostTests(unittest.TestCase):
    """Runs the real server, so calls and chats go through the protocols that Foundry uses."""

    def start_host(self, model):
        # Locally, the server saves chats to disk. Keep them out of the home folder.
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"AGENTSERVER_STATE_ROOT": folder}))
        host = ShoppingHost(configure_observability=None)
        ResponsesHostServer(build_agent(model, SYSTEM_PROMPT, InMemorySaver()), app=host)
        answer_calls(host, build_agent(model, SPOKEN_PROMPT))
        with patch.object(host, "run") as run:
            serve(host)
        run.assert_called_once_with(host="127.0.0.1")
        client = TestClient(host)
        self.enterContext(client)
        return client

    def connect(self, client, reconnect=False):
        call = self.enterContext(client.websocket_connect("/voice_conversation_engine"))
        timeouts = {"first_output_ms": 10000, "idle_ms": 10000, "max_duration_ms": 60000}
        greeting = {} if reconnect else {"greeting": GREETING}
        self.send(
            call,
            "session.start",
            protocol_version="1.0",
            reconnect=reconnect,
            response_timeouts=timeouts,
            **greeting,
        )
        self.assertEqual(call.receive_json()["type"], "session.ready")
        return call

    def send(self, call, kind, **fields):
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        call.send_json({"type": kind, "id": f"m_{kind}", "ts": now, **fields})

    def ask(self, call, text):
        content = [{"type": "input_text", "text": text}]
        self.send(call, "user.message", item_id=f"in_{len(text)}", content=content)
        spoken = []
        while (event := call.receive_json())["type"] != "response.done":
            if event["type"] == "response.output_text.done":
                spoken.append(event["text"])
        return spoken

    def test_one_agent_serves_chats_and_calls_with_different_prompts(self):
        model = ScriptedModel(replies=[["**Hello!**"], ["Hello."]], asked=[])
        client = self.start_host(model)

        chat = client.post("/responses", json={"input": "Hi", "stream": False}).json()
        self.assertEqual(chat["output"][-1]["content"][0]["text"], "**Hello!**")
        self.assertEqual(self.ask(self.connect(client), "Hi"), ["Hello."])
        self.assertEqual(
            [conversation[0][1] for conversation in model.asked], [SYSTEM_PROMPT, SPOKEN_PROMPT]
        )

    def test_calls_stay_separate_and_a_dropped_call_picks_up_where_it_left_off(self):
        model = ScriptedModel(replies=[["One."], ["Two."], ["Three."]], asked=[])
        client = self.start_host(model)

        with patch("voice.get_request_context", return_value=SimpleNamespace(session_id="first")):
            first = self.connect(client)
            self.ask(first, "First caller")
        with patch("voice.get_request_context", return_value=SimpleNamespace(session_id="second")):
            self.ask(self.connect(client), "Second caller")
        self.assertNotIn(("human", "First caller"), model.asked[-1])

        with patch("voice.get_request_context", return_value=SimpleNamespace(session_id="first")):
            first.close()
            self.ask(self.connect(client, reconnect=True), "Still me")
        self.assertEqual(
            model.asked[-1][1:],
            [("ai", GREETING), ("human", "First caller"), ("ai", "One."), ("human", "Still me")],
        )

    def test_only_pages_from_this_computer_can_use_a_local_agent(self):
        client = self.start_host(ScriptedModel(replies=[["Hello."]], asked=[]))

        for origin in ("https://example.com", "http://localhost.example.com:8088", "null"):
            headers = {"Origin": origin}
            with self.subTest(origin):
                chat = client.post("/responses", json={"input": "Hi"}, headers=headers)
                self.assertEqual(chat.status_code, 403)
                with self.assertRaises(WebSocketDenialResponse) as refused:
                    client.websocket_connect(
                        "/voice_conversation_engine", headers=headers
                    ).__enter__()
                self.assertEqual(refused.exception.status_code, 403)

        headers = {"Origin": "http://localhost:8087"}
        chat = client.post("/responses", json={"input": "Hi", "stream": False}, headers=headers)
        self.assertEqual(chat.json()["output"][-1]["content"][0]["text"], "Hello.")

    def test_foundry_can_reach_the_deployed_agent(self):
        settings = {
            "FOUNDRY_HOSTING_ENVIRONMENT": "production",
            "FOUNDRY_PROJECT_ENDPOINT": "https://foundry.example/api/projects/test",
        }
        with patch.dict(os.environ, settings):
            host = ShoppingHost(configure_observability=None)
        with patch.object(host, "run") as run:
            serve(host)
        run.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
