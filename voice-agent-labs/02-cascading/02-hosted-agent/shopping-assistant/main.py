import os

from azure.ai.agentserver.invocations.voice import VoiceAgentServerHost
from azure.ai.agentserver.responses import ResponsesAgentServerHost
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from langchain.agents import create_agent
from langchain_azure_ai.agents.hosting import ResponsesHostServer, FoundryCheckpointSaver
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph.state import CompiledStateGraph

from access import serve
from store_tools import create_return, lookup_order
from voice import answer_calls


SYSTEM_PROMPT = """You are shopping-assistant, a helpful shopping assistant.
Be clear and concise.
Do not request sensitive personal or payment information.
Do not claim to save a return or issue a refund.
For a return request with an order number, ask the customer to confirm it
in a separate reply before looking it up. If they do not have an order
number, help them locate it.
For a wrong-item report, ask what item arrived.
"""

SPOKEN_PROMPT = """# Personality
You are the voice assistant for Street Archive, a store for clothes, shoes, and
accessories. You're friendly, relaxed, and brief. You're an AI, and you say so if
someone asks.

# Environment
You're on a live call. The caller can only hear you and can't see a screen. You get
what the caller says as text, so a word can be wrong. If something doesn't make sense,
ask. Your tools are your only source for orders and returns.

# Tone
- Put the answer first. Use one or two short sentences, then let the caller talk.
- Ask one question at a time.
- Say numbers and prices as words, such as "thirty-eight dollars".
- Never use lists, headings, links, or symbols.
- Don't announce a lookup. The caller hears a short phrase while your tools work.

# Goal
Help the caller with an order or a return.
1. If you don't have the order number, ask for it. Then look up the order.
2. Name the order and the item in your answer, with the number one digit at a time:
   "Order one, zero, zero, one is..." If there's no such order, repeat the number that
   you heard and ask for it again.
3. For a return, ask why they're sending it back, then whether it's unused with its
   tags. Skip what you already know.
4. Say the item and the reason, and ask if you should prepare the return. Call
   create_return only after the caller says yes.
5. Say that the return is only a preview. Nothing was submitted, and no refund was
   issued.

# Guardrails
- Say only what your tools return. Never guess an order detail or a deadline.
- If a tool fails, say that you can't check right now.
- You can't check products or stock, submit a return, or give a refund. Never say that
  you did.
- Don't ask for payment details or other personal information.
- If one of your answers stops in the middle, the caller talked over you there and didn't
  hear the rest. Never say that you told them the rest.
"""


class ShoppingHost(VoiceAgentServerHost, ResponsesAgentServerHost):
    """Serves chats and calls from one container."""


def build_agent(
    model: BaseChatModel, prompt: str, checkpointer: BaseCheckpointSaver | None = None
) -> CompiledStateGraph:
    return create_agent(
        model=model,
        tools=[lookup_order, create_return],
        system_prompt=prompt,
        name="shopping-assistant",
        checkpointer=checkpointer,
    )


def main() -> None:
    endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"].strip()
    model_name = os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"].strip()
    if not endpoint or not model_name:
        raise ValueError(
            "FOUNDRY_PROJECT_ENDPOINT and AZURE_AI_MODEL_DEPLOYMENT_NAME must be non-empty."
        )

    with DefaultAzureCredential() as credential:
        with AIProjectClient(
            endpoint=endpoint,
            credential=credential,
        ) as project:
            with project.get_openai_client() as client:
                settings = {
                    "model": model_name,
                    "use_responses_api": True,
                    "base_url": str(client.base_url),
                    "api_key": get_bearer_token_provider(
                        credential, "https://ai.azure.com/.default"
                    ),
                }
                chat = build_agent(ChatOpenAI(**settings), SYSTEM_PROMPT, FoundryCheckpointSaver())
                # A caller waits in silence, so skip the reasoning that comes before an answer.
                voice = build_agent(
                    ChatOpenAI(**settings, reasoning={"effort": "none"}), SPOKEN_PROMPT
                )

                host = ShoppingHost()
                ResponsesHostServer(chat, app=host)
                answer_calls(host, voice)
                serve(host)


if __name__ == "__main__":
    main()
