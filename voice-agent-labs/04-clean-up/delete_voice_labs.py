"""Delete your voice agents and your orders server. What Setup created stays."""

import sys
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.core.exceptions import ResourceNotFoundError
from dotenv import dotenv_values, unset_key

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import voice_lab

# Voice agents go first. The last one is the prompt agent that GPT-Live asks.
AGENTS = (
    "voice-native", "voice-prompt", "voice-hosted",
    "voice-live-prompt", "voice-live-hosted", "shopping-prompt-voice",
)


def find_agents(client: AIProjectClient, lab_id: str) -> list[str]:
    found = []
    for agent_name in (f"{name}-{lab_id}" for name in AGENTS):
        try:
            client.agents.get(agent_name)
        except ResourceNotFoundError:
            continue
        found.append(agent_name)
    return found


def find_orders_server(client: AIProjectClient, lab_id: str) -> dict[str, tuple[str, ...]]:
    """Look for what the orders deploy.py created, and return the command that deletes each."""
    registry = voice_lab.saved_value("ORDERS_REGISTRY")
    if not registry:
        return {}  # You never deployed it, so you may not have access to look.
    project = voice_lab.project_id()
    group = ("--resource-group", project["group"])
    name, app = f"orders-mcp-{lab_id}", f"mcp-orders-{lab_id}"
    found = {}
    if any(connection.name == name for connection in client.connections.list()):
        found[f"{name} (project connection)"] = (
            "cognitiveservices", "account", "project", "connection", "delete", *group,
            "--name", project["account"], "--project-name", project["project"],
            "--connection-name", name,
        )
    if any(item["name"] == app for item in voice_lab.az("containerapp", "list", *group)):
        found[f"{app} (container app)"] = (
            "containerapp", "delete", *group, "--name", app, "--yes",
        )
    if name in voice_lab.az("acr", "repository", "list", "--name", registry):
        found[f"{name} (container image)"] = (
            "acr", "repository", "delete", "--name", registry, "--repository", name, "--yes",
        )
    return found


def confirmed() -> bool:
    try:
        return input("Type DELETE to continue: ") == "DELETE"
    except EOFError:
        return False


def main() -> None:
    if not voice_lab.saved_value("LAB_ID"):
        raise SystemExit("voice-agent-labs/.env has no LAB_ID, so there's nothing to look for.")
    lab_id = voice_lab.lab_id()
    with voice_lab.project() as client:
        agents = find_agents(client, lab_id)
        server = find_orders_server(client, lab_id)
        if not agents and not server:
            print(f"Nothing is left to delete for LAB_ID {lab_id}.")
            return
        print("This will delete:")
        for name in (*agents, *server):
            print(f"  {name}")
        if not confirmed():
            print("Cancelled. Nothing was deleted.")
            return
        for agent_name in agents:
            client.agents.delete(agent_name)
            print(f"Deleted {agent_name}")
        for name, command in server.items():
            voice_lab.az(*command)
            print(f"Deleted {name}")
    if server:
        # Forget the server, so that a later run of its lab starts from the beginning.
        saved = dotenv_values(voice_lab.ENV_FILE)
        for name in {"ORDERS_CONNECTION", "ORDERS_REGISTRY"} & set(saved):
            unset_key(voice_lab.ENV_FILE, name)


if __name__ == "__main__":
    main()
