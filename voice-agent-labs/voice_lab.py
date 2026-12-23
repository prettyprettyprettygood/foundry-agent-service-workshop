"""Shared by the voice lab scripts: settings, Azure CLI calls, and saved agent versions."""

import json
import os
import re
import secrets
import shutil
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from functools import cache
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import AgentDefinition, MCPTool, VoiceAgentMcpTool
from azure.core.exceptions import AzureError, ResourceNotFoundError
from azure.identity import AzureCliCredential
from dotenv import dotenv_values, set_key

FOLDER = Path(__file__).resolve().parent
ROOT = FOLDER.parent
ENV_FILE = FOLDER / ".env"
AZ = shutil.which("az") or "az"
AZD = shutil.which("azd") or "azd"
PROJECT_ID = re.compile(
    r"/subscriptions/(?P<subscription>[^/]+)/resourceGroups/(?P<group>[^/]+)"
    r"/providers/Microsoft\.CognitiveServices/accounts/(?P<account>[^/]+)"
    r"/projects/(?P<project>[^/]+)/?",
    re.IGNORECASE,
)
# A text model writes words or calls a tool in one reply, not both. Asked to say goodbye
# and then hang up, it often says goodbye and keeps the line open. This description, and an
# instruction to call end_conversation without writing anything, make it hang up every time.
TEXT_MODEL_HANG_UP = (
    "End the conversation when the caller says goodbye or confirms they're finished. "
    "Say a brief farewell."
)


@cache
def azd_value(name: str, folder: str = "setup-foundry") -> str:
    """Read a value that azd saved, or an empty string when there isn't one."""
    result = subprocess.run(
        [AZD, "env", "get-value", name, "--cwd", str(ROOT / folder)],
        capture_output=True, text=True, check=False,
    )
    # azd prints "not found" where the value would be, so go by the exit code.
    return result.stdout.strip() if result.returncode == 0 else ""


def saved_value(name: str) -> str:
    """Look in this terminal's variables, then in voice-agent-labs/.env."""
    return os.environ.get(name) or dotenv_values(ENV_FILE).get(name) or ""


def setting(name: str, hint: str = "Finish Setup first.") -> str:
    """Read a setting from this terminal, voice-agent-labs/.env, or Setup, in that order."""
    value = saved_value(name) or azd_value(name)
    if not value:
        raise SystemExit(f"{name} isn't set. {hint}")
    return value


def save_setting(name: str, value: str) -> None:
    set_key(ENV_FILE, name, value, quote_mode="never")


def lab_id() -> str:
    """Return the ID that keeps your agents apart from other learners', creating it once."""
    value = saved_value("LAB_ID")
    if not value:
        # Use the hosted track's ID if you have one.
        value = azd_value("LAB_ID", ".") or str(secrets.randbelow(900_000) + 100_000)
        save_setting("LAB_ID", value)
    if len(value) > 20 or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", value):
        raise SystemExit("LAB_ID can have up to 20 lowercase letters, digits, and single hyphens.")
    return value


def agent_name(kind: str) -> str:
    """Name one of your voice agents, such as voice-native-123456."""
    return f"voice-{kind}-{lab_id()}"


def hosted_agent() -> str:
    """Name the hosted agent that you deployed in hosted agent Lab 01.2."""
    hosted_lab_id = azd_value("LAB_ID", ".")
    if not hosted_lab_id:
        raise SystemExit("Your azd environment has no LAB_ID. Finish hosted agent Lab 01.2 first.")
    return f"shopping-assistant-{hosted_lab_id}"


def project_id() -> dict[str, str]:
    """Split the project's resource ID into subscription, group, account, and project."""
    match = PROJECT_ID.fullmatch(setting("AZURE_AI_PROJECT_ID"))
    if not match:
        raise SystemExit("AZURE_AI_PROJECT_ID isn't the resource ID of a Foundry project.")
    return match.groupdict()


def az(*command: str) -> object:
    """Run an Azure CLI command in the workshop's subscription and return its JSON output."""
    result = subprocess.run(
        [AZ, *command, "--subscription", project_id()["subscription"], "--output", "json"],
        capture_output=True, text=True, check=False,
    )
    if result.returncode:
        raise SystemExit(result.stderr.strip() or f"az {' '.join(command[:3])} failed.")
    return json.loads(result.stdout or "null")


@contextmanager
def project() -> Iterator[AIProjectClient]:
    """Open your Foundry project, and report an Azure error without a traceback."""
    try:
        with (
            AzureCliCredential() as credential,
            AIProjectClient(
                setting("FOUNDRY_PROJECT_ENDPOINT"), credential, allow_preview=True
            ) as client,
        ):
            yield client
    except AzureError as error:
        raise SystemExit(f"Foundry didn't accept the request. {error.message}") from None


def latest(client: AIProjectClient, agent_name: str) -> AgentDefinition:
    """Load the newest version, so a script keeps the changes you made in the portal."""
    try:
        return client.agents.get(agent_name).versions.latest.definition
    except ResourceNotFoundError:
        raise SystemExit(f"There's no agent named {agent_name} in your project.") from None


def save(client: AIProjectClient, agent_name: str, definition: AgentDefinition) -> str:
    """Save the definition as a new version, and return its number. Earlier versions stay."""
    version = client.agents.create_version(agent_name, definition=definition)
    print(f"Saved {version.name}, version {version.version}")
    return version.version


def mcp_tool(
    client: AIProjectClient,
    label: str,
    connection_name: str,
    kind: type[VoiceAgentMcpTool | MCPTool] = VoiceAgentMcpTool,
) -> VoiceAgentMcpTool | MCPTool:
    """Describe an MCP server. Its project connection holds the address and the sign-in."""
    connection = client.connections.get(connection_name)
    return kind(
        server_label=label,
        server_url=connection.target,
        project_connection_id=connection.name,
        require_approval="never",  # A caller has no way to approve a tool call.
    )
