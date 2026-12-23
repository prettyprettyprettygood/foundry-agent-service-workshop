"""Create a voice agent from your prompt agent's model and instructions."""

import argparse
import sys
from pathlib import Path

from azure.ai.projects.models import (
    PromptAgentDefinition,
    RealtimeAudioFormatsAudioPcm,
    VoiceAgentAudioConfig,
    VoiceAgentAudioInputConfig,
    VoiceAgentAudioOutputConfig,
    VoiceAgentDefinition,
    VoiceAgentInputTranscription,
    VoiceAgentNoiseReduction,
    VoiceAgentServerVadTurnDetection,
    VoiceAgentTemplateGreetingConfig,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import voice_lab

GREETING = "Hi, this is the Street Archive AI assistant. How can I help?"


def build(prompt_agent: PromptAgentDefinition) -> VoiceAgentDefinition:
    sound = RealtimeAudioFormatsAudioPcm(rate=24000)
    return VoiceAgentDefinition(
        model_type="self_deployed",
        model=prompt_agent.model,  # The same deployment that answers your chats
        instructions=prompt_agent.instructions,
        rai_config=prompt_agent.rai_config,  # Its guardrail, if you assigned one
        greeting=VoiceAgentTemplateGreetingConfig(text=GREETING),
        audio=VoiceAgentAudioConfig(
            input=VoiceAgentAudioInputConfig(
                format=sound,
                noise_reduction=VoiceAgentNoiseReduction(type="azure_deep_noise_suppression"),
                turn_detection=VoiceAgentServerVadTurnDetection(
                    silence_duration_ms=500,  # The caller has finished after this much silence.
                    interrupt_response=True,  # The caller can talk over the agent.
                    auto_truncate=True,  # The agent remembers only what the caller heard.
                ),
                # The model never hears the caller. It reads this transcript.
                transcription=VoiceAgentInputTranscription(
                    model="azure-speech-streaming", language="en-US"
                ),
            ),
            output=VoiceAgentAudioOutputConfig(
                format=sound, voice="en-US-AvaNeural", voice_type="azure-standard"
            ),
        ),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt_agent", help="The name of your agent from prompt agent Lab 01.")
    args = parser.parse_args()

    with voice_lab.project() as project:
        prompt_agent = voice_lab.latest(project, args.prompt_agent)
        if not isinstance(prompt_agent, PromptAgentDefinition):
            raise SystemExit(f"{args.prompt_agent} isn't a prompt agent.")
        voice_lab.save(project, voice_lab.agent_name("prompt"), build(prompt_agent))
        if prompt_agent.tools:
            print(f"{args.prompt_agent} also has tools. This copy starts without them.")


if __name__ == "__main__":
    main()
