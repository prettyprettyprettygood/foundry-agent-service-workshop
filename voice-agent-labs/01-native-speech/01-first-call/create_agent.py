"""Create a voice agent in which one model listens, thinks, and speaks."""

import sys
from pathlib import Path

from azure.ai.projects.models import (
    RealtimeAudioFormatsAudioPcm,
    VoiceAgentAudioConfig,
    VoiceAgentAudioInputConfig,
    VoiceAgentAudioOutputConfig,
    VoiceAgentDefinition,
    VoiceAgentEndConversationSystemTool,
    VoiceAgentInputTranscription,
    VoiceAgentNoiseReduction,
    VoiceAgentServerVadTurnDetection,
    VoiceAgentTemplateGreetingConfig,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import voice_lab

FOLDER = Path(__file__).resolve().parent
GREETING = (
    "Hi, this is the Street Archive AI assistant. I can tell you about our stores. "
    "What would you like to know?"
)


def build(deployment: str) -> VoiceAgentDefinition:
    sound = RealtimeAudioFormatsAudioPcm(rate=24000)
    return VoiceAgentDefinition(
        model_type="self_deployed",  # Your deployment, not a model that Foundry hosts for you
        model=deployment,
        instructions=(FOLDER / "instructions.txt").read_text(encoding="utf-8"),
        greeting=VoiceAgentTemplateGreetingConfig(text=GREETING),
        tools=[VoiceAgentEndConversationSystemTool()],  # Lets the agent hang up
        audio=VoiceAgentAudioConfig(
            input=VoiceAgentAudioInputConfig(
                format=sound,
                noise_reduction=VoiceAgentNoiseReduction(type="azure_deep_noise_suppression"),
                turn_detection=VoiceAgentServerVadTurnDetection(
                    silence_duration_ms=500,  # The caller has finished after this much silence.
                    interrupt_response=True,  # The caller can talk over the agent.
                    auto_truncate=True,  # The agent remembers only what the caller heard.
                ),
                # A written copy for you and the trace. The model hears the audio itself.
                transcription=VoiceAgentInputTranscription(model="azure-speech"),
            ),
            output=VoiceAgentAudioOutputConfig(format=sound, voice="marin", voice_type="openai"),
        ),
    )


def main() -> None:
    deployment = voice_lab.setting(
        "REALTIME_DEPLOYMENT", "Run deploy_model.py gpt-realtime-2.1 first."
    )
    with voice_lab.project() as project:
        voice_lab.save(project, voice_lab.agent_name("native"), build(deployment))


if __name__ == "__main__":
    main()
