"""Try the agent on your computer before it takes calls.

This stands in for Foundry's voice service. It sends your questions as text, the way a call would
arrive, and prints the words that a caller would hear.
"""

import argparse
import asyncio
from datetime import UTC, datetime
from time import monotonic
from uuid import uuid4

import aiohttp

from create_agent import GREETING

URL = "http://127.0.0.1:8088/voice_conversation_engine"
TIMEOUTS = {"first_output_ms": 30_000, "idle_ms": 30_000, "max_duration_ms": 60_000}
WORDS_HEARD = 5  # With --interrupt, how much of an answer you hear before you talk over it


async def send(call: aiohttp.ClientWebSocketResponse, kind: str, **fields: object) -> None:
    now = datetime.now(UTC).isoformat()
    await call.send_json({"type": kind, "id": f"m_{uuid4().hex}", "ts": now, **fields})


async def ask(call: aiohttp.ClientWebSocketResponse, question: str, interrupt: bool) -> None:
    """Ask one question, then print the reply and how long each part took to start."""
    print(f"You:     {question}")
    question_id, asked = f"in_{uuid4().hex}", monotonic()
    content = [{"type": "input_text", "text": question}]
    await send(call, "user.message", item_id=question_id, content=content)

    started = stopped = False
    said: dict[str, str] = {}  # The parts of the reply, such as "Let me check that."
    waits: list[float] = []
    async for message in call:
        event = message.json()
        if question_id in event.get("in_reply_to", ()):
            started = True
        if not started:
            continue  # The end of a reply that you talked over
        if event["type"] in {"response.done", "response.none"}:
            break
        if "item_id" not in event:
            continue

        part = event["item_id"]
        said[part] = event["text"] if "text" in event else said.get(part, "") + event["delta"]
        if len(said) > len(waits):
            waits.append(monotonic() - asked)
        words = said[part].split()
        if interrupt and len(words) > WORDS_HEARD:
            said[part] = " ".join(words[:WORDS_HEARD])
            await send(
                call,
                "user.barge_in",
                response_id=event["response_id"],
                item_id=part,
                heard_text=" ".join(said.values()),
            )
            stopped = True
            break
    else:
        raise SystemExit("The agent hung up. Look for an error in its terminal.")

    for text in said.values() or ["(nothing)"]:
        print(f"Agent:   {text}")
    if stopped:
        print("Stopped: you talked over the rest")
    if waits:
        answer = f", answer {waits[-1]:.1f} s" if len(waits) > 1 else ""
        print(f"Waited:  first words {waits[0]:.1f} s{answer}")


async def run(questions: list[str], interrupt: bool) -> None:
    async with (
        asyncio.timeout(60 * len(questions)),
        aiohttp.ClientSession() as http,
        http.ws_connect(URL) as call,
    ):
        await send(
            call,
            "session.start",
            protocol_version="1.0",
            reconnect=False,
            response_timeouts=TIMEOUTS,
            greeting=GREETING,
        )
        if (await call.receive_json())["type"] != "session.ready":
            raise SystemExit("The agent didn't take the call. Look for an error in its terminal.")
        print(f"Agent:   {GREETING}")
        for number, question in enumerate(questions, start=1):
            await ask(call, question, interrupt and number < len(questions))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("questions", nargs="+", help="What the caller says, one turn at a time.")
    parser.add_argument(
        "--interrupt", action="store_true", help="Ask each question while the agent is talking."
    )
    args = parser.parse_args()
    try:
        asyncio.run(run(args.questions, args.interrupt))
    except aiohttp.WSServerHandshakeError:
        raise SystemExit(
            "The agent on port 8088 can't take calls. Check the project path in azure.yaml."
        ) from None
    except aiohttp.ClientConnectionError:
        raise SystemExit(
            "Nothing answered on port 8088. Start your agent with azd ai agent run."
        ) from None
    except TimeoutError:
        raise SystemExit("The agent took too long. Look for an error in its terminal.") from None


if __name__ == "__main__":
    main()
