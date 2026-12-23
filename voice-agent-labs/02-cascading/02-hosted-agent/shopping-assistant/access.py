"""Decide who can reach the agent."""

from urllib.parse import urlsplit

from azure.ai.agentserver.core import AgentServerHost
from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Receive, Scope, Send

THIS_COMPUTER = {"127.0.0.1", "localhost"}


class NoOtherWebsites:
    """Refuses what another website in your browser sends to the agent."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        # Browsers say which website a request comes from. Other programs leave this out.
        origin = dict(scope.get("headers", [])).get(b"origin", b"").decode("latin-1")
        if origin and urlsplit(origin).hostname not in THIS_COMPUTER:
            refusal = PlainTextResponse("This agent doesn't answer other websites.", 403)
            await refusal(scope, receive, send)
        else:
            await self.app(scope, receive, send)


def serve(host: AgentServerHost) -> None:
    """Start the server, and keep it private while it runs on your computer."""
    if host.config.is_hosted:
        host.run()  # Foundry checks who's calling.
    else:
        # Nobody signs in here, and the agent uses your Azure credentials.
        host.add_middleware(NoOtherWebsites)
        host.run(host="127.0.0.1")
