"""Create a GPT-Live voice agent that asks a prompt agent for whatever it has to look up."""

import argparse
import sys
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    LiveInitialSessionAudioOutputParam,
    LiveInitialSessionAudioParam,
    LiveSessionAudioFormatPCMParam,
    MCPTool,
    PromptAgentDefinition,
    Reasoning,
    VoiceAgentLiveDefinition,
    VoiceAgentLiveManagedAgentDelegation,
    VoiceAgentTemplateGreetingConfig,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import voice_lab

FOLDER = Path(__file__).resolve().parent
GREETING = (
    "Hi, this is the Street Archive AI assistant. I can check products, stock, and return rules. "
    "What do you need?"
)


def backend(project: AIProjectClient, original: PromptAgentDefinition) -> PromptAgentDefinition:
    """Describe the agent that looks things up. The caller never talks to it directly."""
    return PromptAgentDefinition(
        model=original.model,
        rai_config=original.rai_config,  # Your agent's guardrail, if you assigned one
        instructions=(FOLDER / "backend.txt").read_text(encoding="utf-8"),
        reasoning=Reasoning(effort="low"),  # Someone is waiting on the line.
        tools=[
            voice_lab.mcp_tool(project, "inventory", "inventory-mcp", MCPTool),
            voice_lab.mcp_tool(project, "refund_policies", "refund-policies-kb", MCPTool),
        ],
    )


def voice(deployment: str, backend_name: str, backend_version: str) -> VoiceAgentLiveDefinition:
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
        # Foundry sends the conversation to this version and brings the answer back.
        delegation=VoiceAgentLiveManagedAgentDelegation(
            agent_name=backend_name, agent_version=backend_version
        ),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt_agent", help="The name of your agent from prompt agent Lab 01.")
    args = parser.parse_args()
    deployment = voice_lab.setting("GPT_LIVE_DEPLOYMENT", "Run deploy_model.py gpt-live-1.2 first.")

    with voice_lab.project() as project:
        original = voice_lab.latest(project, args.prompt_agent)
        if not isinstance(original, PromptAgentDefinition):
            raise SystemExit(f"{args.prompt_agent} isn't a prompt agent.")
        # A separate agent, because your chats would show the labels that GPT-Live needs.
        name = f"shopping-prompt-voice-{voice_lab.lab_id()}"
        version = voice_lab.save(project, name, backend(project, original))
        definition = voice(deployment, name, version)
        voice_lab.save(project, voice_lab.agent_name("live-prompt"), definition)


if __name__ == "__main__":
    main()
