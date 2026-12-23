"""Split the voice agent in two: a front desk, and a specialist that looks up orders."""

import sys
from pathlib import Path

from azure.ai.projects.models import (
    InlineVoiceSubagent,
    VoiceAgentDefinition,
    VoiceAgentEndConversationSystemTool,
    VoiceAgentHandoffCondition,
    VoiceAgentHandoffPolicy,
    VoiceAgentInlineSubagentConfig,
    VoiceAgentTemplateGreetingConfig,
    VoiceAgentTool,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import voice_lab

FOLDER = Path(__file__).resolve().parent
GREETING = (
    "Hi, this is the Street Archive AI assistant. I can check products, stock, return rules, "
    "and your orders. What do you need?"
)


def read(name: str) -> str:
    return (FOLDER / name).read_text(encoding="utf-8")


def split(
    definition: VoiceAgentDefinition,
    store_tools: list[VoiceAgentTool],
    orders_tool: VoiceAgentTool,
) -> None:
    """Give each inline agent its own job, tools, and way back to the other one."""
    hang_up = VoiceAgentEndConversationSystemTool()
    front_desk = InlineVoiceSubagent(
        id="$entrypoint",  # The agent that answers the call always has this name.
        display_description="Front desk: products, stock, and return rules",
        instructions=read("front-desk.txt"),
        tools=[*store_tools, hang_up],
        parallel_tool_calls=False,
        handoff_conditions=[
            VoiceAgentHandoffCondition(
                id="to_orders",
                target="orders",
                condition="The caller asks about an order that they already placed.",
            )
        ],
    )
    orders = InlineVoiceSubagent(
        id="orders",
        display_description="Orders: what was ordered, and whether it can still go back",
        instructions=read("orders.txt"),
        tools=[orders_tool, hang_up],
        parallel_tool_calls=False,
        handoff_conditions=[
            VoiceAgentHandoffCondition(
                id="to_front_desk",
                target="$entrypoint",
                condition="The caller asks about products, prices, stock, or general return rules.",
            )
        ],
    )
    definition.instructions = read("shared.txt")  # Both agents follow this, then their own file.
    definition.greeting = VoiceAgentTemplateGreetingConfig(text=GREETING)
    definition.tools = None  # Each tool now belongs to one agent.
    definition.subagent_config = VoiceAgentInlineSubagentConfig(
        subagents=[front_desk, orders],
        handoff_policy=VoiceAgentHandoffPolicy(max_transfers=8, max_attempts=10),
    )


def main() -> None:
    agent_name = voice_lab.agent_name("native")
    connection = voice_lab.setting("ORDERS_CONNECTION", "Run deploy.py in this folder first.")
    with voice_lab.project() as project:
        definition = voice_lab.latest(project, agent_name)
        split(
            definition,
            store_tools=[
                voice_lab.mcp_tool(project, "inventory", "inventory-mcp"),
                voice_lab.mcp_tool(project, "refund_policies", "refund-policies-kb"),
            ],
            orders_tool=voice_lab.mcp_tool(project, "orders", connection),
        )
        voice_lab.save(project, agent_name, definition)


if __name__ == "__main__":
    main()
