"""Answer GPT-Live's handoffs with your hosted agent."""

import asyncio
import contextlib
import re
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from operator import attrgetter
from pathlib import Path

import httpx2
from azure.ai.projects.aio import AIProjectClient
from azure.ai.projects.aio.operations import AsyncBetaLiveConnection
from azure.ai.projects.models import VersionRefIndicator
from azure.core.exceptions import AzureError
from openai import AsyncOpenAI, DefaultAsyncHttpxClient, OpenAIError, omit

BRIEFING = Path(__file__).resolve().parents[1] / "02-hosted-agent" / "backend.txt"
PAUSE = 500  # Milliseconds of quiet that end a line of the conversation
QUIET = 0.6  # Seconds without new words that mean the caller's request is complete
LONGEST_WAIT = 3  # Seconds to wait for those words
LONGEST_ANSWER = 60  # Seconds to wait for the agent


def connect(
    project: AIProjectClient, name: str, token: Callable[[], Awaitable[str]]
) -> AsyncOpenAI:
    """Set up one client for every call. It keeps its connection open between questions."""
    return project.get_openai_client(
        agent_name=name,
        api_key=token,
        http_client=DefaultAsyncHttpxClient(limits=httpx2.Limits(keepalive_expiry=120)),
    )


async def start_session(project: AIProjectClient, name: str) -> dict[str, str]:
    """Start a sandbox for the hosted agent, and return what each request needs to reach it."""
    try:
        agent = await project.agents.get(name)
        version = VersionRefIndicator(agent_version=agent.versions.latest.version)
        session = await project.agents.create_session(name, version_indicator=version)
    except AzureError:
        return {}  # The first question starts one instead. The caller only waits longer.
    return {"agent_session_id": session.agent_session_id}


@dataclass
class Line:
    """What one side said without stopping."""

    speaker: str
    start: int
    end: int
    text: str = ""

    def __str__(self) -> str:
        return f"{self.speaker}: {self.text.strip()}"


class HostedAgent:
    """Looks things up during one call."""

    def __init__(
        self,
        project: AIProjectClient,
        client: AsyncOpenAI,
        name: str,
        voice: AsyncBetaLiveConnection,
        show: Callable[..., Awaitable[None]],
    ) -> None:
        self.client = client
        self.voice = voice
        self.show = show
        self.said: list[Line] = []  # What was said since the last request
        self.asked: list[Line] = []  # What was sent to the agent, but not answered yet
        self.heard_at = 0.0  # When the caller's latest words arrived
        self.last_answer: str | None = None
        self.work: asyncio.Task[None] | None = None
        # A sandbox takes time to start, so start it while the caller hears the greeting.
        self.session = asyncio.create_task(start_session(project, name))

    def heard(self, speaker: str, text: str, start: int, end: int) -> None:
        """Remember what was said, because a handoff doesn't include the request."""
        # Both sides can talk at once, so look for the line that these words continue.
        line = next((line for line in reversed(self.said) if line.speaker == speaker), None)
        if not line or (line is not self.said[-1] and start - line.end > PAUSE):
            line = Line(speaker, start, end)
            self.said.append(line)
        if line.text.endswith((".", "!", "?")) and text[:1].isalnum():
            text = f" {text}"  # A new sentence, such as after "Let me check.", has no space.
        line.text += text
        line.end = end
        if speaker == "Caller":
            self.heard_at = time.monotonic()

    def hand_off(self, delegation_id: str) -> None:
        """Start on the caller's latest request. It replaces one that isn't finished."""
        if self.work:
            self.work.cancel()
        if self.said and self.said[-1].speaker == "Assistant":
            self.heard_at = time.monotonic()  # The request is still on its way, so give it time.
        self.work = asyncio.create_task(self.answer(delegation_id))

    async def answer(self, delegation_id: str) -> None:
        """Answer one handoff, or tell the caller that it didn't work."""
        try:
            async with asyncio.timeout(LONGEST_ANSWER):
                await self.wait_for_words()
                if request := self.request():
                    await self.ask(delegation_id, request)
                else:
                    await self.say(delegation_id, "What would you like me to check?")
            await self.show("done", id=delegation_id, status="completed")
        except asyncio.CancelledError:
            await self.show("done", id=delegation_id, status="cancelled")
            raise
        except (AzureError, OpenAIError, ConnectionError, RuntimeError, TimeoutError) as error:
            reason = str(error) or f"Your hosted agent took longer than {LONGEST_ANSWER} seconds."
            await self.show("done", id=delegation_id, status="failed", error=reason)
            await self.say(
                delegation_id, "Sorry, I couldn't check that just now. Do you want me to try again?"
            )

    def caller_spoke(self) -> bool:
        """Check whether the caller has said anything since the last request."""
        return any(line.speaker == "Caller" for line in self.said)

    async def wait_for_words(self) -> None:
        """Wait until the caller's request has arrived, because a handoff can overtake it."""
        with contextlib.suppress(TimeoutError):
            async with asyncio.timeout(LONGEST_WAIT):
                while not self.caller_spoke() or time.monotonic() - self.heard_at < QUIET:
                    await asyncio.sleep(0.05)

    def request(self) -> str:
        """Put together what the agent hasn't answered yet, up to the caller's latest words."""
        self.said.sort(key=attrgetter("start"))  # The caller's words can arrive late.
        # What the assistant says next, such as "One moment", goes into the next request.
        while self.caller_spoke():
            self.asked.append(self.said.pop(0))
        return "\n".join(map(str, self.asked))

    async def ask(self, delegation_id: str, request: str) -> None:
        """Ask the agent, and pass on each sentence as soon as it's complete."""
        await self.show("sent", id=delegation_id, text=request)

        messages = [{"role": "user", "content": request}]
        if not self.last_answer:
            # Once is enough. The agent keeps this message with the rest of the conversation.
            messages.insert(0, {"role": "developer", "content": BRIEFING.read_text("utf-8")})
        stream = await self.client.responses.create(
            input=messages,
            previous_response_id=self.last_answer or omit,
            extra_body=await asyncio.shield(self.session),
            stream=True,
        )
        text, reply = "", None
        async with stream:
            async for event in stream:
                if event.type == "response.output_item.added":
                    if event.item.type == "mcp_approval_request":
                        raise RuntimeError(
                            "Your hosted agent waits for an approval, which a caller can't give."
                        )
                    if event.item.type == "function_call":
                        await self.show("tool", id=delegation_id, name=event.item.name)
                elif event.type == "response.output_text.delta":
                    await self.show("answer", id=delegation_id, text=event.delta)
                    *sentences, text = re.split(r"(?<=[.!?])\s+", text + event.delta)
                    for sentence in sentences:
                        await self.say(delegation_id, sentence)
                elif event.type == "response.output_text.done" and text.strip():
                    await self.say(delegation_id, text)
                    text = ""
                elif event.type == "response.completed":
                    reply = event.response
        if not reply or not reply.output_text:
            raise RuntimeError("Your hosted agent didn't finish its answer. Its trace shows why.")

        # A request that failed or was replaced never gets here, so the next one includes it.
        self.last_answer = reply.id
        self.asked.clear()

    async def say(self, delegation_id: str, text: str) -> None:
        """Give GPT-Live something to tell the caller."""
        await self.voice.session.commentary.append(delegation_id=delegation_id, content=text)

    async def close(self) -> None:
        """Stop working when the call ends."""
        tasks = [task for task in (self.session, self.work) if task]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
