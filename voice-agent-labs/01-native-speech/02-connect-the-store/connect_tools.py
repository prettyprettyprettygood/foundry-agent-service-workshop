"""Connect the voice agent to the store's inventory and its return policies."""

import sys
from pathlib import Path

from azure.ai.projects.models import (
    VoiceAgentEndConversationSystemTool,
    VoiceAgentTemplateGreetingConfig,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import voice_lab

FOLDER = Path(__file__).resolve().parent
GREETING = (
    "Hi, this is the Street Archive AI assistant. I can check products, stock, and return rules. "
    "What do you need?"
)


def main() -> None:
    agent_name = voice_lab.agent_name("native")
    with voice_lab.project() as project:
        definition = voice_lab.latest(project, agent_name)
        definition.instructions = (FOLDER / "instructions.txt").read_text(encoding="utf-8")
        definition.greeting = VoiceAgentTemplateGreetingConfig(text=GREETING)
        definition.tools = [
            voice_lab.mcp_tool(project, "inventory", "inventory-mcp"),
            voice_lab.mcp_tool(project, "refund_policies", "refund-policies-kb"),
            VoiceAgentEndConversationSystemTool(),
        ]
        definition.subagent_config = None  # Undoes Part 3 if you come back to this part.
        voice_lab.save(project, agent_name, definition)


if __name__ == "__main__":
    main()
