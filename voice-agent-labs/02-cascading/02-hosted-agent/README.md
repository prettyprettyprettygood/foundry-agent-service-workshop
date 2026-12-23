# Lab 02.2 - Give your hosted agent a voice

**Prerequisite:** Your deployed shopping assistant from
[hosted agent Lab 01.2](../../../hosted-agent-labs/01-hosted-agent/02-deploy-to-foundry-agents/).

**About 40 minutes** · **Deploys a new version of your agent** · **Creates a voice agent**

When you deployed the shopping assistant, you chose the Responses protocol, because
customers type to it. Now the store wants the same assistant to answer the phone. A hosted
agent can serve more than one protocol, so you add a voice protocol next to the one you
have. The agent keeps its name, its model, and its tools, and the chat keeps working.

On a call, the work is split. Foundry's voice service listens to the caller and sends your
code what they said, as text. Your code sends its answer back as text, and the voice
service reads it out. No sound ever reaches your container.

A caller notices things that a reader doesn't: every pause, every extra sentence, and an
agent that keeps talking when they cut in. You'll read how the code deals with that, try it
on your computer, deploy it, and call it.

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

## 2. Review the code changes

The supplied [`shopping-assistant`](shopping-assistant/) folder continues the version from
hosted agent Lab 01.2. It has a new file, `voice.py`, and small changes in `main.py` and
`store_tools.py`. Another new file, [`access.py`](shopping-assistant/access.py), keeps the
agent private while it runs on your computer.

> [!NOTE]
> If you went on to later hosted agent labs, your agent has more than these two order
> tools, such as a Toolbox or memory. This version replaces yours for now. Step 8 brings
> yours back.

### `voice.py`: take part in a call

In a chat, your code gets a message and returns an answer. On a call, one connection stays
open from hello to goodbye, and your code keeps listening while it answers. Open
[`voice.py`](shopping-assistant/voice.py) and find these three parts.

**Fill the silence.** When the model asks for a tool, the answer has to wait for the tool
and then for a second model call. Until then, the caller would hear nothing:

```python
async def fill_silence(self) -> None:
    """Give the caller something to hear while a tool works."""
    await self.end_sentence()
    if self.response_id is None:
        await self.start_speaking()
        self.filler = next(FILLERS)
        await self.session.send(...)
```

If the agent hasn't said anything yet in this reply, the code sends a short, fixed phrase
such as "Let me check that." No model has to write it, so the caller hears it right away.
None of the phrases says that something is done, because nothing is yet.

**Remember only what the caller heard.** Your code writes faster than anyone talks. When a
caller cuts in, the whole answer may already be on its way:

```python
def interrupted(self, event: UserBargeIn) -> None:
    """Stop talking, and remember only what the caller heard."""
    if event.response_id == self.response_id:
        heard = event.heard_text.removeprefix(self.filler).strip()
        self.said = [heard] if heard else []
        self.stop()
```

The voice service reports how much of the answer was played, and only that part goes into
the conversation. Otherwise, the agent would think that it had already told the caller the
price. That's not quite enough on its own: in testing, the model sometimes still said "I
was saying that you paid sixty-nine dollars", because it had the price from the tool. So
the spoken instructions in `main.py` also say that an answer that stops in the middle was
cut off.

**Let a running tool finish.** Speech can stop at any time. A tool that stops halfway
could leave something half done:

```python
def stop(self) -> None:
    """Stop the reply. A tool that's running might change something, so let it finish first."""
    if self.reply_task and not self.using_tool and not self.stopping:
        self.reply_task.cancel()
    self.stopping = True
```

The rest of the file covers what else happens on a call: the caller adds something before
the answer starts, a step fails, or the connection drops.

### `main.py`: one container, two ways to talk to it

One host now serves both protocols:

```python
class ShoppingHost(VoiceAgentServerHost, ResponsesAgentServerHost):
    """Serves chats and calls from one container."""
```

Chats and calls each get their own agent, built from the same model deployment and the
same tools:

```diff
- graph = build_agent(model)
- ResponsesHostServer(graph).run()
+ chat = build_agent(ChatOpenAI(**settings), SYSTEM_PROMPT, FoundryCheckpointSaver())
+ # A caller waits in silence, so skip the reasoning that comes before an answer.
+ voice = build_agent(
+     ChatOpenAI(**settings, reasoning={"effort": "none"}), SPOKEN_PROMPT
+ )
+
+ host = ShoppingHost()
+ ResponsesHostServer(chat, app=host)
+ answer_calls(host, voice)
+ serve(host)
```

They differ where a caller would notice:

| | In a chat | On a call |
| --- | --- | --- |
| Instructions | `SYSTEM_PROMPT`: for a return, asks the customer to confirm the order number before it looks it up | `SPOKEN_PROMPT`: looks it up right away, and repeats the digits together with the answer |
| Thinking | As much as the model does by default. For `gpt-6-luna`, that's `medium`. | None, because a caller hears it as silence |
| Conversation | Saved on every turn, so that a customer can come back tomorrow | Kept in memory until the caller hangs up, so that no turn waits for a save |

Look at the first row again. Asking "Is that order one, zero, zero, one?" takes a whole
extra turn. A lookup changes nothing, so the agent repeats the number with the answer, and
the caller can correct it then. Before it prepares a return, the agent still asks.

The second row depends on your model. `gpt-6-luna` can answer without thinking, but some
models don't accept `none`, and then a caller hears only an apology. If yours doesn't, use
the lowest effort that it accepts. For a model that never reasons, such as `gpt-4o`,
delete the setting.

### `store_tools.py`: accept a spoken order number

A customer types `ORD-1001`. A caller says "O R D one zero zero one" or just "one zero
zero one." Both tools now ask the model for digits, and ignore everything else in the order
number, so either works.

## 3. Point azd at this folder

The root `azure.yaml` still points at the code that you deployed last, and it only declares
the Responses protocol. This command keeps a copy of the file for later, makes both
changes, and shows you the difference:

=== "macOS / Linux (bash)"

    ```bash
    grep -q voice_conversation_engine azure.yaml || cp azure.yaml .azure/before-voice.yaml
    perl -0pi -e 's#project: \S+/shopping-assistant#project: voice-agent-labs/02-cascading/02-hosted-agent/shopping-assistant#; s#^( *)- protocol: responses\n( *version: [^\n]*\n)?#$&$1- protocol: voice_conversation_engine\n$1  version: 1.0.0\n#m unless /voice_conversation_engine/' azure.yaml
    git --no-pager diff --no-index .azure/before-voice.yaml azure.yaml
    ```

=== "Windows (PowerShell)"

    ```powershell
    if (-not (Select-String -Path azure.yaml -Pattern 'voice_conversation_engine' -Quiet)) {
      Copy-Item azure.yaml .azure/before-voice.yaml
    }
    $yaml = (Get-Content azure.yaml -Raw) -replace 'project: \S+/shopping-assistant', 'project: voice-agent-labs/02-cascading/02-hosted-agent/shopping-assistant'
    if ($yaml -notmatch 'voice_conversation_engine') {
      $yaml = $yaml -replace '(?m)^( *)- protocol: responses(\r?\n)( *version: .*\n)?', '$0$1- protocol: voice_conversation_engine$2$1  version: 1.0.0$2'
    }
    Set-Content azure.yaml $yaml -NoNewline
    git --no-pager diff --no-index .azure/before-voice.yaml azure.yaml
    ```

The difference should have these lines. The old path is the version that you deployed last,
so yours may be another one:

```diff
-    project: hosted-agent-labs/01-hosted-agent/02-deploy-to-foundry-agents/shopping-assistant
+    project: voice-agent-labs/02-cascading/02-hosted-agent/shopping-assistant
       - protocol: responses
         version: 2.0.0
+      - protocol: voice_conversation_engine
+        version: 1.0.0
```

**Check:** You see the new path and the two new protocol lines. Look for them yourself:
`azd ai agent doctor` also passes without them, and then every call fails.

## 4. Try it on your computer

Before the agent takes real calls, start it locally, as you did in Lab 01.2. The first
start can take a few minutes, because `azd` installs this folder's packages into its own
environment:

=== "macOS / Linux (bash)"

    ```bash
    agent_name="shopping-assistant-$(azd env get-value LAB_ID)"
    azd ai agent run "$agent_name" --no-client
    ```

=== "Windows (PowerShell)"

    ```powershell
    $agentName = "shopping-assistant-$(azd env get-value LAB_ID)"
    azd ai agent run $agentName --no-client
    ```

**Check:** Wait for the server's `Running on` message on port 8088, and leave this terminal
running. You can ignore warnings about experimental classes.

> The local server doesn't ask anyone to sign in, and the agent uses your Azure credentials.
> That's why `access.py` refuses other computers on your network and other websites in your
> browser. Stop the server with Ctrl+C when you're done.

On Windows on Arm, prepare the environment first, as in
[Windows on Arm local startup](../../../hosted-agent-labs/01-hosted-agent/02-deploy-to-foundry-agents/#windows-on-arm-local-startup).
Use `voice-agent-labs\02-cascading\02-hosted-agent\shopping-assistant\.venv` for `$venv`.

### Ask about an order

You don't need a microphone yet. [`try_voice.py`](try_voice.py) stands in for Foundry's
voice service: it sends your question as text, and prints the words that a caller would
hear.

**Before you run it:** The agent has to look up the order before it can answer. What does
the caller hear first?

In a second terminal at the repository root:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/02-cascading/02-hosted-agent/try_voice.py \
      "What did I buy in order one zero zero one, and how much did I pay?"
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/02-cascading/02-hosted-agent/try_voice.py `
      "What did I buy in order one zero zero one, and how much did I pay?"
    ```

You get lines like these. The numbers only show the format. Yours will differ:

```text
You:     What did I buy in order one zero zero one, and how much did I pay?
Agent:   Let me check that.
Agent:   Order one, zero, zero, one is the Trail Daypack in Forest, and it cost sixty-nine dollars.
Waited:  first words 0.4 s, answer 1.0 s
```

**Check:** The agent says a short phrase first. The answer then has the order number, "Trail
Daypack," and "sixty-nine dollars."

### Talk over the answer

With `--interrupt`, the script cuts in after the first few words and asks the next question.

**Before you run it:** The agent may already have sent the price when you cut in. What
should it say when you ask for the last thing that it told you?

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/02-cascading/02-hosted-agent/try_voice.py --interrupt \
      "What did I buy in order one zero zero one, and how much did I pay?" \
      "Sorry, I talked over you. What was the last thing you told me?"
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/02-cascading/02-hosted-agent/try_voice.py --interrupt `
      "What did I buy in order one zero zero one, and how much did I pay?" `
      "Sorry, I talked over you. What was the last thing you told me?"
    ```

**Check:** After `Stopped:`, the agent says that it had only got to the order number. It
doesn't claim that it already told you the price, though it may tell you now.

### Check the chat

The same server still answers chats:

=== "macOS / Linux (bash)"

    ```bash
    agent_name="shopping-assistant-$(azd env get-value LAB_ID)"
    azd ai agent invoke "$agent_name" --local --protocol responses \
      "What did I buy in order ORD-1001, and how much did I pay?"
    ```

=== "Windows (PowerShell)"

    ```powershell
    $agentName = "shopping-assistant-$(azd env get-value LAB_ID)"
    azd ai agent invoke $agentName --local --protocol responses `
      "What did I buy in order ORD-1001, and how much did I pay?"
    ```

**Check:** The reply names the Trail Daypack and its $69 price. This one is for reading, so
it can say `$69`.

Stop the server with Ctrl+C.

## 5. Deploy a new version

Deployment can incur hosting and build usage. From the repository root:

=== "macOS / Linux (bash)"

    ```bash
    agent_name="shopping-assistant-$(azd env get-value LAB_ID)"
    azd deploy "$agent_name"
    azd ai agent show "$agent_name"
    azd ai agent endpoint show "$agent_name" --output json
    ```

=== "Windows (PowerShell)"

    ```powershell
    $agentName = "shopping-assistant-$(azd env get-value LAB_ID)"
    azd deploy $agentName
    azd ai agent show $agentName
    azd ai agent endpoint show $agentName --output json
    ```

This deploys a **new version of the same agent**. `Agent version created; waiting for
activation` and repeated status polls are normal.

**Check:** The status is `active`. In the last command's output, `endpoints` has an address
for `voice_conversation_engine`.

## 6. Create the voice agent and call it

Your code can take part in a call now, but it still can't hear or speak. A voice agent does
that. [`create_agent.py`](create_agent.py) creates one with your hosted agent as its
**conversation engine**, which means that your code writes every answer:

```python
VoiceAgentDefinition(
    # Your hosted agent writes every answer, so this one has no model, prompt, or tools.
    conversation_engine=VoiceHostedAgentConversationEngine(name=hosted_agent),
    greeting=VoiceAgentTemplateGreetingConfig(text=GREETING),
    audio=VoiceAgentAudioConfig(...),
)
```

The `audio` settings turn speech into text, choose the voice, and decide whose turn it is.
After half a second of silence, the caller has finished. When the caller talks over the
agent, it stops.

The definition names your hosted agent without a version, so every new call uses the newest
one. You don't need to create the voice agent again after you change your code.

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/02-cascading/02-hosted-agent/create_agent.py
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/02-cascading/02-hosted-agent/create_agent.py
    ```

**Check:** You see a line such as `Saved voice-hosted-123456, version 1`. The last part of
the name is your `LAB_ID`.

**Before you call:** You'll ask about an order and then return it. At what point should the
agent ask for your confirmation?

1. In [Foundry](https://ai.azure.com/), open your project, select **Build** > **Agents**,
   and open your `voice-hosted` agent.
2. Put on your headphones. In the playground, select **Start** (or **Start session**) and
   allow the microphone. The first call can take up to a minute to start.
3. After the greeting, ask, "What did I buy in order one zero zero one?" Talk over the
   answer once.
4. Say, "I want to send it back. It's too small for my laptop, it's unused, and it still
   has its tags."
5. When the agent asks whether to prepare the return, say, "Yes, please."

**Check:**

- You hear a short phrase, then "one, zero, zero, one" together with the answer.
- The agent stops when you talk over it.
- It asks before it prepares the return. Afterwards, it says that this is only a preview
  and that no refund was issued.

End the call yourself when you're done. This agent can't hang up, because your code has
no tool for that, and an open call keeps costing money.

If the call doesn't start, repeat the last command of step 5. Without an address for
`voice_conversation_engine`, your agent can't take calls.

## 7. Find the slowest step

Start with numbers. This script makes a real call, plays recorded questions, and times the
replies:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/call_agent.py hosted \
      "What did I buy in order one zero zero one, and how much did I pay?" \
      "Can I still return it?"
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/call_agent.py hosted `
      "What did I buy in order one zero zero one, and how much did I pay?" `
      "Can I still return it?"
    ```

In the `Waited:` lines, **first sound** is when the caller hears something again. For the
first question, that's the short phrase. The voice service can't see the tools in your
code, so there are no `Tool:` lines, and **answer** shows the same time as the first sound.
The trace tells you when the real answer started.

**Check:** The last line is `RESULT: 2 of 2 questions answered`.

A **trace** shows what happened during a call, and each **span** in it is one step.

**Before you open it:** What does a caller wait for the longest: speech to text, the model,
the tool, or text to speech?

1. On your `voice-hosted` agent's page, open **Traces** and select your most recent call.
2. In **Trajectories**, expand the first question. The voice service's spans show when it
   noticed speech, turned it into text, and read out the answer.
3. Find the steps of your own code: `chat` for each model call, and
   `execute_tool lookup_order`. If they aren't in this trace, open **Traces** on your
   `shopping-assistant` agent.

**Check:** You can name the slowest step. You also see two model calls for the question
that needed a lookup.

If the trace doesn't appear, wait a few minutes and refresh. You need **Log Analytics
Reader** access to see traces. If only the tool span is missing, your agent isn't allowed
to send it yet.
[Let the agent send its tool spans](../../../hosted-agent-labs/02-observability-and-evals/01-observability/#let-the-agent-send-its-tool-spans)
fixes that once for all versions.

| If this takes the longest | Try this |
| --- | --- |
| The model | A faster text model or shorter instructions. This version already skips thinking. If the agent then picks the wrong tool, change `none` to `low` in `main.py`. |
| The model, several times in one turn | A tool that answers the whole question in one call. |
| A tool | A quicker source, or less data in the result. |
| The pause before anything starts | A shorter pause, such as `voice-agent-labs/set_pause.py hosted 400`. If it's too short, the agent cuts people off. |

[Hosted agent Lab 07](../../../hosted-agent-labs/07-latency/) goes further into measuring a
hosted agent.

## 8. Go back to your chat version

Do this when you're done calling and want to continue with the hosted agent labs. In
`azure.yaml`, each of those labs replaces the folder of the lab before it with its own, so
the file has to name that folder again. Going back also returns any tools that you added
there.

Your voice agent can't take calls after this. To call it again, repeat steps 3 and 5.

=== "macOS / Linux (bash)"

    ```bash
    agent_name="shopping-assistant-$(azd env get-value LAB_ID)"
    cp .azure/before-voice.yaml azure.yaml
    azd deploy "$agent_name"
    azd ai agent invoke "$agent_name" --new-session --new-conversation \
      "What did I buy in order ORD-1001?"
    azd ai agent endpoint show "$agent_name" --output json
    ```

=== "Windows (PowerShell)"

    ```powershell
    $agentName = "shopping-assistant-$(azd env get-value LAB_ID)"
    Copy-Item .azure/before-voice.yaml azure.yaml
    azd deploy $agentName
    azd ai agent invoke $agentName --new-session --new-conversation `
      "What did I buy in order ORD-1001?"
    azd ai agent endpoint show $agentName --output json
    ```

**Check:** The reply names the Trail Daypack, or asks you to confirm the order number
first, as the chat version from Lab 01.2 may do. The last command's output no longer has
an address for `voice_conversation_engine`.

## What you learned

One container can answer both chats and calls. The voice service takes care of the sound,
and your code still only reads and writes text. What makes it work on a call is what you
changed around the model: spoken instructions, no thinking time, a phrase while a tool
works, and a conversation that matches what the caller heard.

## References

- [Use a hosted agent as the conversation engine in a voice agent](https://learn.microsoft.com/azure/foundry/how-to/voice-first-with-hosted-agent)
- [Choose how to reuse your existing agent](https://learn.microsoft.com/azure/foundry/agents/how-to/migrate-from-voice-live#choose-how-to-reuse-your-existing-agent)
- [Reasoning effort for voice and other fast responses](https://learn.microsoft.com/azure/foundry/openai/how-to/reasoning)
- [Conversation engine samples](https://github.com/microsoft-foundry/foundry-samples/tree/main/samples/python/hosted-agents/bring-your-own/conversation_engine)

You've finished Option 2. To compare it with the others, [choose another option](../../).

[Next: Lab 04 - Clean up](../../04-clean-up/)

<details>
<summary>Optional: Do this lab with a coding agent</summary>

> Use the run-lab skill to guide me through `voice-agent-labs/02-cascading/02-hosted-agent`.
> Show me the changes in `voice.py` and `main.py` before we run anything. Ask before you
> deploy, and pause while I make the call.

</details>
