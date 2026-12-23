"""Create a voice agent that listens and speaks for your hosted agent."""

import sys
from pathlib import Path

from azure.ai.projects.models import (
    RealtimeAudioFormatsAudioPcm,
    VoiceAgentAudioConfig,
    VoiceAgentAudioInputConfig,
    VoiceAgentAudioOutputConfig,
    VoiceAgentDefinition,
    VoiceAgentInputTranscription,
    VoiceAgentNoiseReduction,
    VoiceAgentServerVadTurnDetection,
    VoiceAgentTemplateGreetingConfig,
    VoiceHostedAgentConversationEngine,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import voice_lab

PROTOCOL = "voice_conversation_engine"
GREETING = (
    "Hi, this is the Street Archive AI assistant. I can look up an order or help with a return. "
    "What do you need?"
)


def build(hosted_agent: str) -> VoiceAgentDefinition:
    sound = RealtimeAudioFormatsAudioPcm(rate=24000)
    return VoiceAgentDefinition(
        # Your hosted agent writes every answer, so this one has no model, prompt, or tools.
        conversation_engine=VoiceHostedAgentConversationEngine(name=hosted_agent),
        greeting=VoiceAgentTemplateGreetingConfig(text=GREETING),
        audio=VoiceAgentAudioConfig(
            input=VoiceAgentAudioInputConfig(
                format=sound,
                noise_reduction=VoiceAgentNoiseReduction(type="azure_deep_noise_suppression"),
                turn_detection=VoiceAgentServerVadTurnDetection(
                    silence_duration_ms=500,  # The caller has finished after this much silence.
                    interrupt_response=True,  # The caller can talk over the agent.
                    auto_truncate=True,  # Cuts the saved reply to what the caller heard.
                ),
                # Your hosted agent never hears the caller. It gets this transcript.
                transcription=VoiceAgentInputTranscription(model="azure-speech", language="en-US"),
            ),
            output=VoiceAgentAudioOutputConfig(
                format=sound, voice="en-US-AvaNeural", voice_type="azure-standard"
            ),
        ),
    )


def main() -> None:
    hosted_agent = voice_lab.hosted_agent()
    with voice_lab.project() as project:
        # Foundry would accept an agent that can't take calls, and then every call would fail.
        versions = voice_lab.latest(project, hosted_agent).protocol_versions
        if versions and PROTOCOL not in [version.protocol for version in versions]:
            raise SystemExit(f"{hosted_agent} can't take calls yet. Deploy this lab's code first.")
        voice_lab.save(project, voice_lab.agent_name("hosted"), build(hosted_agent))


if __name__ == "__main__":
    main()
