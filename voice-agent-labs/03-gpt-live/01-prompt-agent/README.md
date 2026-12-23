# Lab 03.1 - Hand work to your prompt agent

**Prerequisite:** Your prompt agent from
[prompt agent Lab 01](../../../prompt-agent-labs/01-prompt-agent/), and the inventory apps
that setup deploys by default.

**About 30 minutes** · **Deploys a voice model and creates two agents** · **Leaves your prompt agent as it is**

"Do you have the crew tee in ink, size medium? Oh, and it's a gift. Can she bring it back
if it doesn't fit?" An agent that takes turns has to choose. It can let the second question
wait until the stock check is done, or it can drop the check and start over.

You'll create a pair of agents. One talks with the caller, and the other looks things up
in the meantime. Then you'll call them, change your mind while a lookup is running, and
find that moment in the trace.

## 1. Install the packages

From the repository root, install the voice labs' packages into the workshop's Python
environment. All voice labs share them, so you only do this once.

=== "macOS / Linux (bash)"

    ```bash
    uv venv --python 3.14 --allow-existing
    uv pip install -r voice-agent-labs/requirements.txt
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv venv --python 3.14 --allow-existing
    uv pip install -r voice-agent-labs/requirements.txt
    ```

If the install fails, see
[Package installation troubleshooting](../../../getting-started/01-prerequisites/#package-installation-troubleshooting).

## 2. Deploy GPT-Live

A voice agent can use GPT-Live only from a deployment in your own project. Create one:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/deploy_model.py gpt-live-1.2
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/deploy_model.py gpt-live-1.2
    ```

If your project already has a deployment of this model, the script uses that one.
Otherwise, it creates one with whichever deployment type has enough quota:

- **Global Standard** can process a call in any Azure region.
- **Data Zone Standard** keeps processing within one data zone, such as the EU or the US.

**Check:** The last line starts with `Ready: gpt-live-1.2`. An idle deployment costs
nothing, but it reserves some of your subscription's quota.

If you share a project, the instructor can run this first. Run it yourself too: the script
then finds that deployment and saves its name for the next steps. You all share one limit:
ten GPT-Live calls at the same time, unless
[your subscription's tier](https://learn.microsoft.com/azure/foundry/openai/quotas-limits#gpt-live-concurrent-session-limits)
allows more.

Creating a deployment needs two roles: Contributor or Foundry Account Owner on the Foundry
resource, and one that can read the subscription's quota, such as
[Cognitive Services Usages Reader](https://learn.microsoft.com/azure/foundry/openai/how-to/quota#prerequisites).
If you're an Owner or Contributor of the subscription, you have both. With Foundry User,
you can use a deployment but not create one.

## 3. See who does what

| | Talks with the caller | Looks things up |
| --- | --- | --- |
| Agent | `voice-live-prompt` | `shopping-prompt-voice` |
| Model | `gpt-live-1.2` | The same as your prompt agent |
| Instructions | [`voice.txt`](voice.txt) | [`backend.txt`](backend.txt) |
| Tools | None | The store's inventory and return policies |

The first agent knows how to hold a conversation, and when to ask for help. This part of
`voice.txt` decides that:

```text
Delegate to the backend when:
- The caller asks about a product, a price, stock, a store, or a return rule.
- The caller changes or corrects something that you already handed over.
Do not delegate when:
- You can answer from the conversation or from a result that you already have.
- You need a short answer from the caller before the request is clear.
- The caller is greeting you, thanking you, or making small talk.
```

`voice.txt` also shapes how the two sides share the conversation. Other voice agents have
settings for that, such as how long a pause has to be before the agent answers. A GPT-Live
agent has none, so you describe what you want in words. If you change the text, keep the
headings `Backchannel policy`, `Interruption policy`, and `Delegation policy`, because
OpenAI [recommends them](https://developers.openai.com/api/docs/guides/live-prompting) for
this model. A **backchannel** is a short sound, such as "mm-hmm", that shows you're
listening.

The second agent never talks to the caller. Its answers go to GPT-Live, so `backend.txt`
asks for a fixed format:

```text
[commentary] Yes, the umbrella comes in navy, and it's $24. Which store should I check?
[thinking] It also comes in black and in green.
```

- **`[commentary]`** is for the caller. GPT-Live says it in its own words.
- **`[thinking]`** is for GPT-Live. It keeps this in mind in case the caller asks.

If an answer has any other format, Foundry passes none of it on. Someone who chats with
your prompt agent would see these labels, so the script leaves that agent alone and
creates a second one with the same model.

## 4. Create both agents

[`create_agent.py`](create_agent.py) starts with the agent that looks things up:

```python
PromptAgentDefinition(
    model=original.model,
    rai_config=original.rai_config,  # Your agent's guardrail, if you assigned one
    instructions=(FOLDER / "backend.txt").read_text(encoding="utf-8"),
    reasoning=Reasoning(effort="low"),  # Someone is waiting on the line.
    tools=[
        voice_lab.mcp_tool(project, "inventory", "inventory-mcp", MCPTool),
        voice_lab.mcp_tool(project, "refund_policies", "refund-policies-kb", MCPTool),
    ],
)
```

- **Both tools are MCP servers that Setup connected to your project.**
  [Prompt agent Lab 02.3](../../../prompt-agent-labs/02-tools-and-skills/03-mcp/) shows how
  such a connection works.
- **Neither tool asks for approval.** They only read, and a caller has nothing to click.
- **`low` keeps the thinking short.** The caller can keep talking in the meantime, but
  they're still waiting for an answer. A model that never reasons, such as `gpt-4o`,
  doesn't accept this setting. If your prompt agent uses one, delete the line.

Then it creates the agent that talks, and tells Foundry who gets the questions:

```python
# Foundry sends the conversation to this version and brings the answer back.
delegation=VoiceAgentLiveManagedAgentDelegation(
    agent_name=backend_name, agent_version=backend_version
),
```

The version is fixed, so an edit to the second agent in the portal doesn't reach callers.
To change either agent, edit its text file and run the script again.

Run it with the exact name of your prompt agent. You find the name in
[Foundry](https://ai.azure.com/) under **Build** > **Agents**. Replace
`shopping-prompt-demo` with it:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/03-gpt-live/01-prompt-agent/create_agent.py \
      shopping-prompt-demo
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/03-gpt-live/01-prompt-agent/create_agent.py `
      shopping-prompt-demo
    ```

**Check:** You see two lines, such as `Saved shopping-prompt-voice-123456, version 1` and
`Saved voice-live-prompt-123456, version 1`. The last part of each name is your `LAB_ID`.

## 5. Test the agent that looks things up

If this agent gets something wrong, a call only makes the mistake harder to find. So ask
it in writing first.

**Before you ask:** This agent can't look up orders. How should its answer to a question
about an order start?

1. In Foundry, open your project, select **Build** > **Agents**, and open your
   `shopping-prompt-voice` agent.
2. In the playground, ask, "Do you have the Archive Cotton Crew Tee in ink, size medium?
   How much is it?"
3. Start a new chat and ask, "Where's my order 1001?"

**Check:** Both answers start with `[commentary]`. The first one says 33 online, 11 in New
York, and $38. The second one says that it can't look up orders. Even that answer needs the
label, or it never reaches the caller.

## 6. Call it

On a call, you hear the conversation but not the work behind it. This lab has its own web
page, which shows both. Start it, and leave it running:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/03-gpt-live/web-page/server.py
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/03-gpt-live/web-page/server.py
    ```

When the terminal says `Running on http://127.0.0.1:8090`, open that address in Chrome or
Edge. The page calls your agent with your own Azure sign-in, so it only works on this
computer.

**Before you call:** You'll make small talk, and you'll ask about a product. Which of the
two does GPT-Live hand over?

1. Put on your headphones. Choose **Prompt agent**, select **Call**, and allow the
   microphone. The first call to a new voice agent can take a minute.
2. After the greeting, say, "Hi! How's your day going?"
3. Ask, "Do you have the Archive Cotton Crew Tee in ink, size medium?"
4. While the card says `Working…`, keep talking: "It's a gift for my sister."
5. After the answer, ask, "What about the store in Texas?"

**Check:**

- Small talk doesn't create a card under **Handoffs to your agent**. The question about
  the tee does.
- GPT-Live reacts to the gift while the card still says `Working…`.
- You hear 33 online and 11 in New York. The card shows which tools your agent called and
  what it answered.

Compare the `[commentary]` text on the card with what you heard. Then look at `[thinking]`.
If the Texas store is in there, GPT-Live could answer your last question without asking
again.

## 7. Change your mind

**Before you try it:** You ask about one size, and then you want another one. What happens
to the lookup that's already running?

1. Ask, "Do you have that tee in ink, size small?"
2. Before you hear the answer, say, "Actually, make that a large."
3. While GPT-Live tells you about the large one, talk over it: "Great, that's all I
   needed."

**Check:** You hear about size large, not small: 41 online and 7 in Texas. When you talk
over the answer, GPT-Live stops. Then read the cards. What they show depends on how soon
you changed your mind:

| When you said "make that a large" | What the cards show |
| --- | --- |
| Within about a second | One card, for size large. GPT-Live waited until you'd finished. |
| Later | A card for size small and one for size large. Both say `Done`, even if the small one was still `Working…` when you changed your mind. GPT-Live tells you only about the large one. |

You may also see a short extra card that says `Stopped after …, before it was done.`
GPT-Live started it, but there was nothing new to ask.

In step 2, your new request replaced the old one's answer, but not its work: the lookup for
size small ran to the end, and nobody heard it. In step 3, you only stopped the speech. Had
your agent still been working, it would have carried on. Two things follow from that:

- **A finished card doesn't mean that the caller heard the answer.** They may have talked
  over it.
- **A replaced request may already have done something.** That doesn't matter for a lookup.
  If your agent books or refunds, make each action safe to repeat, and let the agent check
  what happened before it says so.

When you're done, select **Hang up**. Then press Ctrl+C in the terminal to stop the page.

## 8. Find that moment in the trace

A **trace** shows what happened during a call, and each **span** in it is one step. The
traces of other voice agents are split into turns. This one isn't, because both sides can
talk at once.

**Before you open it:** You kept talking while your agent worked. How could a trace show
that?

In Foundry, open your `voice-live-prompt` agent, open **Traces**, and select your most
recent call. In **Trajectories**, look for these spans:

| Span | What it covers |
| --- | --- |
| `conversation` | The whole call |
| `audio_input` | One stretch of your speech |
| `audio_output` | One stretch of GPT-Live's speech |
| `delegation` | One handoff. Inside it, `chat` is a model call, and `execute_tool` is a tool call. |

**Check:** On the timeline, a speech span overlaps a `delegation` span. With an agent that
takes turns, that would be silence.

The `delegation` span ends when your agent is done. The caller may hear the answer later
than that, or not at all.

If the trace doesn't appear, wait a few minutes and refresh. You need **Log Analytics
Reader** access to see traces.

Now you know where to start:

| If you see this | Try this |
| --- | --- |
| Many `chat` spans in one handoff | A tool that answers the whole question in one call. |
| A handoff for small talk | A clearer rule under `Do not delegate when` in `voice.txt`. |
| An answer about the store, but no handoff | Another case under `Delegate to the backend when` in `voice.txt`. |
| `invalid_delegation_result` or `result_too_large` on a card | A stricter `backend.txt`. The answer broke the format or was too long. |

## What you learned

GPT-Live keeps the conversation going while another agent works, so a lookup no longer
means silence. For that, both agents need clear instructions: one about when to ask, and
one about how to answer. And because callers can change their mind at any time, your agent
has to cope with work that's replaced halfway through.

## References

- [Use GPT-Live in a voice agent (preview)](https://learn.microsoft.com/azure/foundry/agents/how-to/gpt-live-integration)
- [Delegate work in GPT-Live](https://learn.microsoft.com/azure/foundry/openai/how-to/gpt-live-delegation)
- [Traces for voice agents](https://learn.microsoft.com/azure/foundry/agents/concepts/voice-agent-observability)
- [Prompt agent delegation sample](https://github.com/microsoft/voice-agent/blob/main/samples/gpt_live/python/prompt_agent_delegation_tools.py)

If you don't have a hosted agent, you've finished Option 3. To compare it with the others,
[choose another option](../../), or continue with [Lab 04 - Clean up](../../04-clean-up/).

[Next: Lab 03.2 - Hand work to your hosted agent](../02-hosted-agent/)

<details>
<summary>Optional: Do this lab with a coding agent</summary>

> Use the run-lab skill to guide me through `voice-agent-labs/03-gpt-live/01-prompt-agent`.
> Ask me for my prompt agent's name. Pause while I call the agent, and ask what I expect
> before I change my mind on the call.

</details>
