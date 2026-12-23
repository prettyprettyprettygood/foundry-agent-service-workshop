"""Swap the chat instructions for ones written to be heard."""

import sys
from pathlib import Path

from azure.ai.projects.models import (
    VoiceAgentEndConversationSystemTool,
    VoiceAgentTemplateGreetingConfig,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import voice_lab

FOLDER = Path(__file__).resolve().parent
# Says what the agent can do, so callers don't start with something it can't.
GREETING = (
    "Hi, this is the Street Archive AI assistant. I can help you get a return started. "
    "What would you like to send back?"
)
# Names that a general speech model is likely to get wrong.
STORE_WORDS = [
    "Street Archive",
    "Archive Cotton Crew Tee",
    "Summit Waterproof Hiking Boot",
    "Trail Daypack",
]


def main() -> None:
    agent_name = voice_lab.agent_name("prompt")
    with voice_lab.project() as project:
        definition = voice_lab.latest(project, agent_name)
        definition.instructions = (FOLDER / "spoken.txt").read_text(encoding="utf-8")
        definition.greeting = VoiceAgentTemplateGreetingConfig(text=GREETING)
        definition.audio.input.transcription.phrase_list = STORE_WORDS
        definition.tools = [  # Lets the agent hang up
            VoiceAgentEndConversationSystemTool(description=voice_lab.TEXT_MODEL_HANG_UP)
        ]
        definition.interim_response = None  # Undoes the next step if you come back to this one.
        voice_lab.save(project, agent_name, definition)


if __name__ == "__main__":
    main()
