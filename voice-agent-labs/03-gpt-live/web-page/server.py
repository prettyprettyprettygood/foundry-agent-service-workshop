"""Serve the call page, and connect each call to one of your GPT-Live voice agents."""

import asyncio
import contextlib
import sys
import weakref
from base64 import b64decode
from collections.abc import AsyncIterator, Mapping
from functools import partial
from pathlib import Path

from aiohttp import WSCloseCode, WSMsgType, web
from aiohttp.typedefs import Handler
from azure.ai.projects.aio import AIProjectClient
from azure.ai.projects.aio.operations import AsyncBetaLiveConnection
from azure.core.exceptions import AzureError, ResourceNotFoundError
from azure.identity.aio import AzureCliCredential, get_bearer_token_provider

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import voice_lab
from hosted_agent import HostedAgent, connect

FOLDER = Path(__file__).resolve().parent
PAGE_FILES = {
    "/": "index.html",
    "/page.css": "page.css",
    "/call.js": "call.js",
    "/mic.js": "mic.js",
}
PORT = 8090
# Calls use your Azure sign-in, so other websites in your browser mustn't be able to start one.
HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
ORIGINS = {f"http://{host}" for host in HOSTS}
REFUSAL = f"Open http://127.0.0.1:{PORT} instead."
LONGEST_START = 60  # Seconds to wait for the voice agent to pick up
LONGEST_CALL = 10 * 60  # Seconds. GPT-Live is billed by time, and a tab is easy to forget.
LONGEST_GOODBYE = 15  # Seconds to wait for the session to close


class CallServer:
    """Serves the page, and signs in once for all of its calls."""

    def __init__(self) -> None:
        self.endpoint = voice_lab.setting("FOUNDRY_PROJECT_ENDPOINT")
        self.voice_agents = {"prompt": voice_lab.agent_name("live-prompt")}
        self.hosted_agent = ""
        if voice_lab.azd_value("LAB_ID", "."):  # You've done hosted agent Lab 01.2.
            self.voice_agents["hosted"] = voice_lab.agent_name("live-hosted")
            self.hosted_agent = voice_lab.hosted_agent()
        self.pages: weakref.WeakSet[web.WebSocketResponse] = weakref.WeakSet()

    async def sign_in(self, _app: web.Application) -> AsyncIterator[None]:
        """Get everything that takes time ready before the first call."""
        async with (
            AzureCliCredential() as credential,
            AIProjectClient(self.endpoint, credential, allow_preview=True) as self.project,
        ):
            token = get_bearer_token_provider(credential, "https://ai.azure.com/.default")
            await token()
            if self.hosted_agent:
                self.client = connect(self.project, self.hosted_agent, token)
            yield

    async def agents(self, _request: web.Request) -> web.Response:
        """Tell the page which of your voice agents exist."""
        found = []
        try:
            for kind, name in self.voice_agents.items():
                with contextlib.suppress(ResourceNotFoundError):
                    await self.project.agents.get(name)
                    found.append(kind)
        except AzureError as error:
            raise web.HTTPBadGateway(text=error.message) from None
        return web.json_response(found)

    async def call(self, request: web.Request) -> web.WebSocketResponse:
        """Run one call, with the page on one side and your voice agent on the other."""
        if request.headers.get("Origin") not in ORIGINS:
            raise web.HTTPForbidden(text=REFUSAL)
        kind = request.query.get("agent", "")
        if kind not in self.voice_agents:
            raise web.HTTPNotFound(text="There's no such voice agent.")

        page = web.WebSocketResponse(heartbeat=20)
        await page.prepare(request)
        self.pages.add(page)
        helper = None
        try:
            async with self.project.beta.voice_agents.live.connect(
                agent_name=self.voice_agents[kind], heartbeat=20
            ) as voice:
                if kind == "hosted":
                    helper = HostedAgent(
                        self.project, self.client, self.hosted_agent, voice, partial(show, page)
                    )
                await wait_for_start(voice)
                await show(page, "ready")
                listening = asyncio.create_task(listen(page, voice))
                try:
                    await speak(page, voice, helper)
                finally:
                    listening.cancel()
                    await asyncio.gather(listening, return_exceptions=True)
        except (AzureError, ConnectionError, RuntimeError, TimeoutError) as error:
            # Foundry refused the call. The rest of this message would be a long URL.
            status = getattr(error.__cause__, "status", None)
            text = f"Foundry refused the call with HTTP status {status}." if status else str(error)
            await show(page, "error", text=text)
        finally:
            if helper:
                await helper.close()
            await page.close()
        return page

    async def hang_up(self, _app: web.Application) -> None:
        """End the calls that are still open when you stop the server."""
        for page in list(self.pages):
            await page.close(code=WSCloseCode.GOING_AWAY)


async def show(page: web.WebSocketResponse, kind: str, **details: object) -> None:
    """Tell the page what happened, unless its tab has closed."""
    with contextlib.suppress(ConnectionResetError):
        await page.send_json({"type": kind, **details})


async def wait_for_start(voice: AsyncBetaLiveConnection) -> None:
    """Wait until the session has started. It can't take the caller's sound before that."""
    try:
        async with asyncio.timeout(LONGEST_START):
            while (event := await voice.recv()).get("type") != "session.started":
                if event.get("type") == "error":
                    raise RuntimeError(event["error"]["message"])
    except TimeoutError:
        raise TimeoutError(
            "Your voice agent didn't pick up within a minute. The first call after you create or "
            "change an agent can be slow. Try again."
        ) from None


async def listen(page: web.WebSocketResponse, voice: AsyncBetaLiveConnection) -> None:
    """Pass on the caller's sound until they hang up, then end the session."""
    try:
        async with asyncio.timeout(LONGEST_CALL):
            async for message in page:
                if message.type is not WSMsgType.BINARY:
                    break  # The page sends text only when the caller hangs up.
                await voice.session.input_audio.append(audio=message.data)
    except TimeoutError:
        await show(page, "error", text=f"This page ends a call after {LONGEST_CALL // 60} minutes.")
    finally:
        await voice.session.close()
    await asyncio.sleep(LONGEST_GOODBYE)
    await voice.close()  # speak() normally sees the session close long before this.


async def speak(
    page: web.WebSocketResponse, voice: AsyncBetaLiveConnection, helper: HostedAgent | None
) -> None:
    """Pass on what the voice agent says and does until the session has closed."""
    async for event in voice:
        match event.get("type"):
            case "session.output_audio.delta":
                with contextlib.suppress(ConnectionResetError):
                    await page.send_bytes(b64decode(event["delta"]))
            case "session.input_transcript.delta" | "session.output_transcript.delta" as kind:
                words = {
                    "speaker": "Caller" if kind.startswith("session.input") else "Assistant",
                    "text": event["delta"],
                    "start": event["start_ms"],
                    "end": event["end_ms"],
                }
                await show(page, "words", **words)
                if helper:
                    helper.heard(**words)
            case "session.delegation.created":
                delegation_id = event["delegation"]["id"]
                await show(page, "handoff", id=delegation_id)
                if helper:
                    helper.hand_off(delegation_id)
            # Foundry reports on a prompt agent's work with these two.
            case "response.event":
                await show_progress(page, event.get("delegation_id"), event["event"])
            case "session.delegation.done":
                await show(
                    page, "done", id=event.get("delegation_id"), status=event["status"],
                    error=event.get("error_code"),
                )
            case "error":
                await show(page, "error", text=event["error"]["message"])
            case "session.closed":
                await show(page, "ended", seconds=event["usage"]["seconds"], reason=event["reason"])
                return
    raise ConnectionError("The connection to your voice agent dropped.")


async def show_progress(
    page: web.WebSocketResponse, delegation_id: str | None, event: Mapping
) -> None:
    """Show the tools that a prompt agent called, and its answer as it writes it."""
    match event:
        case {"type": "response.output_item.done", "item": {"type": "mcp_call", "name": name}}:
            await show(page, "tool", id=delegation_id, name=name)
        case {"type": "response.output_text.delta", "delta": text}:
            await show(page, "answer", id=delegation_id, text=text)


@web.middleware
async def check_address(request: web.Request, handler: Handler) -> web.StreamResponse:
    """Refuse a website that has pointed its own name at your computer."""
    if request.host not in HOSTS:
        raise web.HTTPForbidden(text=REFUSAL)
    return await handler(request)


async def page_file(request: web.Request) -> web.FileResponse:
    """Send one of the page's files. The browser checks for a new version on every reload."""
    return web.FileResponse(
        FOLDER / PAGE_FILES[request.path], headers={"Cache-Control": "no-cache"}
    )


def create_app(server: CallServer) -> web.Application:
    app = web.Application(middlewares=[check_address])
    app.cleanup_ctx.append(server.sign_in)
    app.on_shutdown.append(server.hang_up)
    app.router.add_get("/agents", server.agents)
    app.router.add_get("/call", server.call)
    for path in PAGE_FILES:
        app.router.add_get(path, page_file)
    return app


def main() -> None:
    app = create_app(CallServer())
    try:
        web.run_app(app, host="127.0.0.1", port=PORT)
    except AzureError as error:
        raise SystemExit(f"Azure didn't accept your sign-in. {error.message}") from None
    except OSError:
        raise SystemExit(f"Port {PORT} is in use. Stop the other server, then try again.") from None


if __name__ == "__main__":
    main()
