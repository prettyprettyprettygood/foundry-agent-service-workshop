"""Answer calls with a LangGraph agent.

Foundry's voice service listens and speaks. It sends this code what the caller said, as text,
and reads out the text that this code sends back.
"""

import asyncio
import itertools
import logging
from contextlib import aclosing

from azure.ai.agentserver.core import get_request_context
from azure.ai.agentserver.invocations.voice import (
    InputTextPart,
    ResponseCreated,
    ResponseDone,
    ResponseNone,
    ResponseOutputTextDelta,
    ResponseOutputTextDone,
    ResponseTimeout,
    Session,
    SessionReady,
    SessionRejected,
    SessionStart,
    UserBargeIn,
    UserMessage,
    VoiceAgentServerHost,
    new_item_id,
    new_response_id,
)
from langchain_core.messages import AIMessage, AIMessageChunk, AnyMessage, HumanMessage, ToolMessage
from langgraph.graph.state import CompiledStateGraph

logger = logging.getLogger(__name__)

# Said while a tool works, because the answer has to wait for a second model call.
FILLERS = itertools.cycle(["Let me check that.", "One moment.", "I'm looking that up."])
APOLOGY = "Sorry, something went wrong on my side. Could you say that again?"


class Call:
    """One call: the conversation so far, and the reply in progress."""

    def __init__(self, agent: CompiledStateGraph, session: Session, greeting: str | None) -> None:
        self.agent = agent
        self.session = session
        self.history: list[AnyMessage] = []
        self.said = [greeting] if greeting else []  # The agent's words that aren't in history yet
        self.inbox: list[UserMessage] = []  # The caller's words that aren't in history yet
        self.unanswered: list[str] = []  # IDs of the messages that this reply will answer
        self.reply_task: asyncio.Task[None] | None = None
        self.response_id: str | None = None  # Set once the reply starts to speak
        self.item_id: str | None = None  # Set while a sentence is being sent
        self.filler = ""
        self.using_tool = self.stopping = False

    # What the voice service tells us

    def hear(self, message: UserMessage) -> None:
        """Answer the caller. If they add something before the reply starts, answer it all."""
        self.inbox.append(message)
        if self.reply_task is None:
            self.start_reply()
        elif self.response_id is None:
            self.stop()

    def interrupted(self, event: UserBargeIn) -> None:
        """Stop talking, and remember only what the caller heard."""
        if event.response_id == self.response_id:
            heard = event.heard_text.removeprefix(self.filler).strip()
            self.said = [heard] if heard else []
            self.stop()

    def timed_out(self, event: ResponseTimeout) -> None:
        """Drop what the voice service has stopped waiting for."""
        expired = event.item_ids or ()
        self.inbox = [message for message in self.inbox if message.item_id not in expired]
        self.unanswered = [item_id for item_id in self.unanswered if item_id not in expired]
        if event.response_id == self.response_id and not self.unanswered:
            self.stop()

    def hang_up(self) -> None:
        self.inbox.clear()
        self.stop()

    # The reply in progress

    def start_reply(self) -> None:
        self.reply_task = asyncio.create_task(self.reply())
        self.reply_task.add_done_callback(self.reply_ended)

    def reply_ended(self, _task: asyncio.Task[None]) -> None:
        self.reply_task = None
        if self.inbox:
            self.start_reply()

    def stop(self) -> None:
        """Stop the reply. A tool that's running might change something, so let it finish first."""
        if self.reply_task and not self.using_tool and not self.stopping:
            self.reply_task.cancel()
        self.stopping = True

    async def reply(self) -> None:
        """Answer everything the caller has said since the last reply."""
        if self.said:
            self.history.append(AIMessage(" ".join(self.said)))
        for message in self.inbox:
            words = [part.text for part in message.content if isinstance(part, InputTextPart)]
            self.history.append(HumanMessage(" ".join(words)))
            self.unanswered.append(message.item_id)
        self.said, self.inbox, self.filler = [], [], ""
        self.response_id = self.item_id = None
        self.using_tool = self.stopping = False

        try:
            await self.run_agent()
        except Exception:
            if self.session.termination:
                return  # The call dropped, so nobody is waiting.
            logger.exception("The agent couldn't finish its reply.")
            if not self.stopping:
                await self.end_sentence()
                await self.say(APOLOGY)
        if not self.stopping:
            await self.finish()

    async def run_agent(self) -> None:
        steps = self.agent.astream({"messages": self.history}, stream_mode=["messages", "values"])
        async with aclosing(steps):
            async for kind, data in steps:
                if kind == "messages":
                    chunk = data[0]
                    if isinstance(chunk, AIMessageChunk):
                        if chunk.tool_call_chunks:
                            await self.fill_silence()
                        if chunk.text:
                            await self.say(chunk.text)
                    continue
                # A step is done. Keep it once every tool call has its result.
                latest = data["messages"][-1]
                self.using_tool = isinstance(latest, AIMessage) and bool(latest.tool_calls)
                if isinstance(latest, ToolMessage):
                    self.history, self.said = data["messages"], []
                    if self.stopping:
                        return

    async def fill_silence(self) -> None:
        """Give the caller something to hear while a tool works."""
        await self.end_sentence()
        if self.response_id is None:
            await self.start_speaking()
            self.filler = next(FILLERS)
            await self.session.send(
                ResponseOutputTextDone(
                    response_id=self.response_id, item_id=new_item_id(), text=self.filler
                )
            )

    async def say(self, text: str) -> None:
        if self.response_id is None:
            await self.start_speaking()
        if self.item_id is None:
            self.item_id = new_item_id()
            self.said.append("")
        self.said[-1] += text
        await self.session.send(
            ResponseOutputTextDelta(response_id=self.response_id, item_id=self.item_id, delta=text)
        )

    async def start_speaking(self) -> None:
        self.response_id = new_response_id()
        answering, self.unanswered = tuple(self.unanswered), []
        await self.session.send(
            ResponseCreated(response_id=self.response_id, in_reply_to=answering)
        )

    async def end_sentence(self) -> None:
        if self.item_id:
            item_id, self.item_id = self.item_id, None
            await self.session.send(
                ResponseOutputTextDone(
                    response_id=self.response_id, item_id=item_id, text=self.said[-1]
                )
            )

    async def finish(self) -> None:
        await self.end_sentence()
        if self.response_id:
            await self.session.send(ResponseDone(response_id=self.response_id))
        else:
            # The voice service waits for a reply to every message, even if there's nothing to say.
            answering, self.unanswered = tuple(self.unanswered), []
            await self.session.send(ResponseNone(in_reply_to=answering))


def answer_calls(host: VoiceAgentServerHost, agent: CompiledStateGraph) -> None:
    """Pass each event from the voice service to the call it belongs to."""
    calls: dict[Session, Call] = {}
    closed: dict[str | None, Call] = {}

    @host.on_session_start
    async def start(session: Session, event: SessionStart) -> None:
        if event.protocol_version != "1.0":
            await session.send(SessionRejected(code="protocol_mismatch", retriable=False))
            return
        call = closed.pop(get_request_context().session_id, None)
        if call and event.reconnect:
            call.session = session  # The connection dropped, so carry on where the call left off.
        else:
            call = Call(agent, session, event.greeting)
        calls[session] = call
        await session.send(SessionReady())

    @host.on_user_message
    async def message(session: Session, event: UserMessage) -> None:
        calls[session].hear(event)

    @host.on_user_barge_in
    async def barge_in(session: Session, event: UserBargeIn) -> None:
        calls[session].interrupted(event)

    @host.on_response_timeout
    async def timeout(session: Session, event: ResponseTimeout) -> None:
        calls[session].timed_out(event)

    @host.on_connection_terminating
    def close(session: Session) -> None:
        if call := calls.pop(session, None):
            call.hang_up()
            closed[get_request_context().session_id] = call
