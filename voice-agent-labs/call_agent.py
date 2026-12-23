"""Call a voice agent with typed questions, and time how long the caller waits.

Azure Speech reads each question aloud, so every call sounds the same and you can compare
two versions of an agent.
"""

import argparse
import asyncio
import hashlib
import math
from array import array
from dataclasses import dataclass, field
from html import escape
from time import monotonic
from urllib.parse import urlsplit

import aiohttp
from azure.ai.projects.aio import AIProjectClient
from azure.core.exceptions import AzureError
from azure.identity.aio import AzureCliCredential

import voice_lab

RATE = 24_000  # 24 kHz, 16-bit, one channel, like every agent in these labs.
FRAME = RATE * 2 // 10  # 100 ms of sound
CALLER = "en-US-AndrewNeural"
AUDIO = voice_lab.FOLDER / ".audio"
TOOLS = {"mcp_call", "function_call"}


async def say(question: str, endpoint: str, credential: AzureCliCredential) -> bytes:
    """Turn a question into speech once, and keep the audio for later calls."""
    saved = AUDIO / f"{hashlib.sha256(f'{CALLER} {question}'.encode()).hexdigest()[:16]}.pcm"
    if saved.exists():
        return saved.read_bytes()
    account = urlsplit(endpoint).hostname.split(".")[0]
    token = await credential.get_token("https://cognitiveservices.azure.com/.default")
    words = escape(question).replace("...", '<break time="700ms"/>')
    ssml = (
        '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">'
        f'<voice name="{CALLER}">{words}</voice></speak>'
    )
    async with (
        aiohttp.ClientSession() as http,
        http.post(
            f"https://{account}.cognitiveservices.azure.com/tts/cognitiveservices/v1",
            data=ssml.encode(),
            headers={
                "Authorization": f"Bearer {token.token}",
                "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": "raw-24khz-16bit-mono-pcm",
                "User-Agent": "voice-agent-labs",
            },
        ) as response,
    ):
        if response.status != 200:
            raise ConnectionError(f"Azure Speech returned {response.status} {response.reason}.")
        audio = trim(await response.read())
    AUDIO.mkdir(exist_ok=True)
    saved.write_bytes(audio)
    return audio


def trim(audio: bytes) -> bytes:
    """Cut the silence around the words, so timing starts at the caller's last word."""
    samples = array("h", audio)
    loud = [index for index, sample in enumerate(samples) if abs(sample) > 300]
    if not loud:
        raise ConnectionError("Azure Speech returned silence.")
    return samples[loud[0] : loud[-1] + 1].tobytes()


@dataclass
class Turn:
    """One question and its reply. Times are clock readings in seconds."""

    asked: float | None = None  # The caller's last word
    noticed: float | None = None  # The agent decided that the caller had finished
    first: float | None = None  # The first sound of the reply
    answer: float | None = None  # The first sound after the last tool call or handoff
    talked: float = 0.0  # Seconds of speech in the reply
    saying: str | None = None  # The ID of the speech that's arriving
    filler: str | None = None  # The ID of the last speech that wasn't the answer
    noticed_early: bool = False
    failed: bool = False
    hung_up: bool = False
    replies: set[str] = field(default_factory=set)
    heard: str = ""
    said: str = ""
    said_in: str | None = None  # The ID of the speech that the last words belong to
    steps: list[str] = field(default_factory=list)

    def not_answered(self) -> None:
        """Everything said so far was a filler, like "Let me check," and not the answer."""
        self.answer = None
        self.filler = self.saying

    @property
    def replied(self) -> bool:
        # A text model can hang up without a word, and that's a reply to "Bye!" too.
        return bool(self.answer or self.hung_up)


class Call:
    """A microphone that never stops, and a record of what the agent does."""

    def __init__(self, connection) -> None:
        self.connection = connection
        self.ready = asyncio.Event()
        self.ended = False
        self.words = bytearray()  # Speech waiting to be sent. Otherwise, the caller is silent.
        self.running: set[str] = set()  # Replies, tools, and handoffs that haven't finished.
        self.tools: dict[str, float] = {}
        self.playing_until = 0.0  # Audio arrives faster than a speaker plays it.
        self.last_event = 0.0
        self.turn = Turn(asked=monotonic())  # The greeting answers nobody.

    async def send_microphone(self) -> None:
        """Send 100 ms of sound every 100 ms, as a real microphone does."""
        await self.ready.wait()
        due = monotonic()
        while not self.ended:
            frame = bytes(self.words[:FRAME])
            del self.words[:FRAME]
            try:
                await self.connection.input_audio_buffer.append(audio=frame.ljust(FRAME, b"\0"))
            except ConnectionError:
                return  # The call ended. listen() finds out why.
            if frame and not self.words:
                self.turn.asked = monotonic()
            due += 0.1
            await asyncio.sleep(max(0.0, due - monotonic()))

    async def listen(self) -> None:
        async for event in self.connection:
            self.last_event = monotonic()
            self.handle(event, self.last_event)
        self.ended = True
        self.ready.set()

    def handle(self, event, now: float) -> None:
        turn = self.turn
        item = event.get("item") or {}
        match event.get("type"):
            case "error" | "warning" as kind:
                # Most don't end the call. A tool server that's down only takes its tools away.
                problem = event.get(kind) or {}
                label = f"{kind.title()}:"
                print(f"{label:<9}{problem.get('code')}: {problem.get('message')}")
            case "session.updated":
                self.ready.set()
            case "mcp_list_tools.in_progress":
                self.running.add(event["item_id"])
            case "mcp_list_tools.completed":
                self.running.discard(event["item_id"])
            case "mcp_list_tools.failed":
                self.running.discard(event["item_id"])
                turn.steps.append("Tools:   a server didn't answer, so its tools are missing")

            case "input_audio_buffer.speech_started":
                # A real client stops playing here, which is what makes an interruption work.
                if self.playing_until > now:
                    turn.steps.append("Stopped: the agent heard you and went quiet")
                self.playing_until = now
                self.running = {"caller"}
            case "input_audio_buffer.speech_stopped":
                self.running.discard("caller")
                turn.noticed = now
                turn.noticed_early |= turn.asked is None
            case "conversation.item.input_audio_transcription.completed":
                turn.heard = f"{turn.heard} {event['transcript'].strip()}".strip()

            case "response.created":
                if "next reply" in self.running:
                    turn.not_answered()  # A filler can also start after its tool is done.
                self.running -= {"caller", "next reply"}
                self.running.add("reply")
                turn.replies.add(event["response"]["id"])
            case "response.output_audio.delta" if event["response_id"] in turn.replies:
                heard_at = max(now, self.playing_until)
                seconds = len(event["delta"]) * 3 / 4 / (RATE * 2)
                self.playing_until = heard_at + seconds
                turn.talked += seconds
                turn.saying = event["item_id"]
                if turn.asked is None:
                    return  # The agent took a pause for the end, so this isn't the reply.
                turn.first = turn.first or heard_at
                if turn.saying != turn.filler:
                    turn.answer = turn.answer or heard_at
            case "response.output_audio_transcript.delta" if event["response_id"] in turn.replies:
                if event.get("item_id") != turn.said_in:
                    turn.said += " "  # A filler and the answer are separate items.
                    turn.said_in = event.get("item_id")
                turn.said += event["delta"]
            case "response.done":
                self.running.discard("reply")
                reply = event["response"]
                if reply.get("status") == "failed":
                    turn.not_answered()
                    turn.failed = True
                    error = (reply.get("status_details") or {}).get("error") or {}
                    turn.steps.append(f"Failed:  {error.get('code')}: {error.get('message')}")
                elif any(entry.get("type") in TOOLS for entry in reply.get("output") or []):
                    # The agent used a tool. The answer comes in another reply.
                    self.running.add("next reply")
                    turn.said += " "

            case "response.output_item.added" if is_tool(item):
                self.running.add(item["id"])
                self.tools[item["id"]] = now
            case "response.output_item.done" if is_tool(item):
                self.running.discard(item["id"])
                turn.not_answered()
                took = now - self.tools.pop(item["id"], now)
                result = "failed" if item.get("error") else f"{took:.1f} s"
                turn.steps.append(f"Tool:    {item.get('name')} {item.get('arguments')} ({result})")
            case "response.output_item.done" if item.get("name") == "end_conversation":
                self.running.add("hang-up")  # The service hangs up after the goodbye plays.
            case "session.end_conversation.completed":
                self.running.discard("hang-up")
                turn.hung_up = True
            case "session.end_conversation.cancelled":
                self.running.discard("hang-up")
                turn.steps.append("Hang-up: cancelled, so the call stays open")
            case "session.handoff.started":
                self.running.add("handoff")
            case "session.handoff.completed":
                self.running.discard("handoff")
                turn.not_answered()
                took = event["duration_ms"] / 1000
                turn.steps.append(f"Handoff: to {event['to_node_id']} ({took:.1f} s)")
            case "session.handoff.aborted":
                self.running -= {"handoff", "next reply"}
                turn.not_answered()
                # After an error, the agent might not say anything else.
                turn.failed |= event.get("reason") == "error"
                turn.steps.append(f"Handoff: stopped ({event.get('reason')})")

    def ask(self, words: bytes) -> None:
        self.turn = Turn()
        self.words += words

    async def finish_turn(self, limit: float, interrupt: bool = False) -> Turn:
        """Wait until the agent has finished answering, or has started if you interrupt."""
        turn = self.turn
        deadline = monotonic() + limit
        while monotonic() < deadline and not self.ended:
            await asyncio.sleep(0.05)
            if interrupt and turn.first and monotonic() > turn.first + 1.5:
                return turn
            quiet_since = max(self.last_event, self.playing_until)
            over = (turn.replied or turn.failed) and not self.running
            if over and monotonic() > quiet_since + 1.5:
                return turn
        if self.running - {"hang-up"}:
            turn.not_answered()  # Time ran out, or the call ended in the middle of something.
        return turn


def is_tool(item: dict) -> bool:
    # A handoff looks like a tool call too, but it has events of its own.
    return item.get("type") in TOOLS and item.get("name") != "handoff"


def show(turn: Turn) -> None:
    if turn.heard:
        print(f"Heard:   {turn.heard}")
    for step in turn.steps:
        print(step)
    print(f"Agent:   {' '.join(turn.said.split()) or '(nothing)'}")
    if turn.hung_up:
        print("Hung up: the agent ended the call")
    if turn.noticed_early:
        print("Note:    the agent took a pause for the end of your question")


def show_waits(turn: Turn) -> None:
    if turn.first:
        waits = [f"first sound {turn.first - turn.asked:.1f} s"]
        if turn.noticed and turn.noticed > turn.asked:
            waits.insert(0, f"noticed you'd finished {turn.noticed - turn.asked:.1f} s")
        if turn.answer:
            waits.append(f"answer {turn.answer - turn.asked:.1f} s")
        print(f"Waited:  {', '.join(waits)}")


async def call(
    project: AIProjectClient, agent: str, questions: list[tuple[str, bytes]], interrupt: bool
) -> list[Turn]:
    """Make one call, ask every question in order, and hang up."""
    async with (
        project.voice_agents.realtime.connect(agent_name=agent) as connection,
        asyncio.TaskGroup() as tasks,
    ):
        phone = Call(connection)
        workers = [tasks.create_task(phone.listen()), tasks.create_task(phone.send_microphone())]
        try:
            async with asyncio.timeout(60):
                await phone.ready.wait()
        except TimeoutError:
            raise ConnectionError("The agent didn't start the call within a minute.") from None
        # Let the agent finish its greeting, which also gives its tools time to load.
        show(await phone.finish_turn(limit=30))
        turns = []
        for number, (question, words) in enumerate(questions, 1):
            if phone.ended:
                print("\nThe agent ended the call.")
                break
            print(f"\nYou:     {question}")
            phone.ask(words)
            cut_short = interrupt and number < len(questions)
            turn = await phone.finish_turn(limit=60, interrupt=cut_short)
            turns.append(turn)
            show(turn)
            show_waits(turn)
            if turn.talked and not cut_short:
                print(f"Talked:  {turn.talked:.0f} s")
        for worker in workers:
            worker.cancel()
    return turns


def summarize(label: str, waits: list[float]) -> None:
    """Half of the waits were p50 or less, and nine in ten were p90 or less."""
    waits.sort()
    p50, p90 = (waits[math.ceil(share * len(waits)) - 1] for share in (0.5, 0.9))
    print(f"{label} p50 {p50:.1f} s, p90 {p90:.1f} s ({len(waits)} turns)")


async def run(args: argparse.Namespace) -> bool:
    endpoint = voice_lab.setting("FOUNDRY_PROJECT_ENDPOINT")
    agent = voice_lab.agent_name(args.agent)
    async with (
        AzureCliCredential() as credential,
        AIProjectClient(endpoint, credential, allow_preview=True) as project,
    ):
        questions = [(text, await say(text, endpoint, credential)) for text in args.questions]
        turns = []
        for number in range(1, args.repeat + 1):
            print(f"\nCalling {agent}" + (f", call {number} of {args.repeat}" * (args.repeat > 1)))
            turns += await call(project, agent, questions, args.interrupt)
    answered = [turn for turn in turns if turn.replied]
    timed = [turn for turn in answered if turn.answer]
    if len(timed) > 1:
        print()
        summarize("First sound:", [turn.first - turn.asked for turn in timed])
        summarize("Answer:     ", [turn.answer - turn.asked for turn in timed])
    asked = len(questions) * args.repeat
    print(f"\nRESULT: {len(answered)} of {asked} questions answered")
    return len(answered) == asked


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("agent", help="Which agent to call: native, prompt, or hosted.")
    parser.add_argument(
        "questions", nargs="+", help="What to say, one question per turn. Use ... for a pause."
    )
    parser.add_argument("--repeat", type=int, default=1, help="Number of calls to make.")
    parser.add_argument(
        "--interrupt", action="store_true", help="Ask each question while the agent is talking."
    )
    args = parser.parse_args()
    try:
        passed = asyncio.run(run(args))
    except Exception as error:
        while isinstance(error, ExceptionGroup):
            error = error.exceptions[0]
        if isinstance(error, (AzureError, OSError, aiohttp.ClientError)):
            raise SystemExit(f"The call failed: {error}") from None
        raise
    raise SystemExit(not passed)


if __name__ == "__main__":
    main()
