"""Create a GPT-Live voice agent that asks your app for whatever it has to look up."""

import sys
from pathlib import Path

from azure.ai.projects.models import (
    LiveInitialSessionAudioOutputParam,
    LiveInitialSessionAudioParam,
    LiveSessionAudioFormatPCMParam,
    VoiceAgentLiveClientDelegation,
    VoiceAgentLiveDefinition,
    VoiceAgentTemplateGreetingConfig,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import voice_lab

FOLDER = Path(__file__).resolve().parent
GREETING = (
    "Hi, this is the Street Archive AI assistant. I can look up an order or help with a return. "
    "What do you need?"
)


def voice(deployment: str) -> VoiceAgentLiveDefinition:
    """Describe the agent that listens and speaks."""
    return VoiceAgentLiveDefinition(
        model_type="self_deployed",
        model=deployment,
        instructions=(FOLDER / "voice.txt").read_text(encoding="utf-8"),
        greeting=VoiceAgentTemplateGreetingConfig(text=GREETING),
        audio=LiveInitialSessionAudioParam(
            format=LiveSessionAudioFormatPCMParam(rate=24000),
            output=LiveInitialSessionAudioOutputParam(voice="marin"),
        ),
        # Foundry can't pass the work to a hosted agent, so the app on the call does it.
        delegation=VoiceAgentLiveClientDelegation(),
    )


def main() -> None:
    hosted_agent = voice_lab.hosted_agent()
    deployment = voice_lab.setting("GPT_LIVE_DEPLOYMENT", "Run deploy_model.py gpt-live-1.2 first.")

    with voice_lab.project() as project:
        voice_lab.latest(project, hosted_agent)  # Stops here if you haven't deployed it.
        voice_lab.save(project, voice_lab.agent_name("live-hosted"), voice(deployment))


if __name__ == "__main__":
    main()
