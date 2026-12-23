"""Give the voice agent the platform team's Toolbox, and fill the silence while a tool runs."""

import sys
from datetime import timedelta
from pathlib import Path

from azure.ai.projects.models import (
    VoiceAgentEndConversationSystemTool,
    VoiceAgentStaticInterimResponseConfig,
    VoiceAgentTemplateGreetingConfig,
    VoiceAgentToolboxTool,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import voice_lab

FOLDER = Path(__file__).resolve().parent
GREETING = (
    "Hi, this is the Street Archive AI assistant. I can check products, stock, and return rules, "
    "or help you start a return. What do you need?"
)


def main() -> None:
    agent_name = voice_lab.agent_name("prompt")
    with voice_lab.project() as project:
        toolbox = project.toolboxes.get(voice_lab.setting("SHOPPING_TOOLBOX_NAME"))
        definition = voice_lab.latest(project, agent_name)
        definition.instructions = (FOLDER / "spoken-with-tools.txt").read_text(encoding="utf-8")
        definition.greeting = VoiceAgentTemplateGreetingConfig(text=GREETING)
        definition.tools = [
            VoiceAgentToolboxTool(
                toolbox_name=toolbox.name, toolbox_version=toolbox.default_version
            ),
            VoiceAgentEndConversationSystemTool(description=voice_lab.TEXT_MODEL_HANG_UP),
        ]
        # Fixed phrases, so nothing has to write them while the caller waits.
        definition.interim_response = VoiceAgentStaticInterimResponseConfig(
            triggers=["tool"],
            texts=["Let me check that.", "One moment.", "I'm looking that up."],
            latency_threshold_ms=timedelta(milliseconds=500),
        )
        voice_lab.save(project, agent_name, definition)


if __name__ == "__main__":
    main()
