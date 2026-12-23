# Lab 01.1 - Make your first call

**Prerequisite:** [Getting ready](../../../getting-started/).

**About 25 minutes** · **Deploys a voice model and creates a voice agent**

In a chat, a customer sees dots while the assistant works. On a call, they hear nothing,
and after a second or two they ask, "Hello? Are you there?" So before the assistant
learns anything about the store, make sure that it's pleasant to talk to.

You'll deploy the voice model, create a voice agent that can only talk, and call it. Then
you'll measure what the caller waits for and change it.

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

## 2. Deploy the voice model

`gpt-realtime-2.1` is a speech-to-speech model: audio goes in, and audio comes out.
Deploy it to your project:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/deploy_model.py gpt-realtime-2.1
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/deploy_model.py gpt-realtime-2.1
    ```

If your project already has a deployment of this model, the script uses that one.
Otherwise, it creates one with whichever deployment type has enough quota:

- **Global Standard** can process a call in any Azure region.
- **Data Zone Standard** keeps processing within one data zone, such as the EU or the US.

**Check:** The last line starts with `Ready: gpt-realtime-2.1`. An idle deployment costs
nothing, but it reserves some of your subscription's quota.

If you share a project, the instructor can run this first. The script asks for enough
quota for one person, so for ten people they'd add `--capacity 50`. Its last line shows the
capacity that it got, and later runs don't change it. Run it yourself too: the script then
finds that deployment and saves its name for the next steps.

Creating a deployment needs two roles: Contributor or Foundry Account Owner on the Foundry
resource, and one that can read the subscription's quota, such as
[Cognitive Services Usages Reader](https://learn.microsoft.com/azure/foundry/openai/how-to/quota#prerequisites).
If you're an Owner or Contributor of the subscription, you have both. With Foundry User,
you can use a deployment but not create one.

## 3. Create the voice agent

A voice agent is a Foundry agent with audio settings. [`create_agent.py`](create_agent.py)
defines one. This is most of it:

```python
VoiceAgentDefinition(
    model_type="self_deployed",
    model=deployment,
    instructions=(FOLDER / "instructions.txt").read_text(encoding="utf-8"),
    greeting=VoiceAgentTemplateGreetingConfig(text=GREETING),
    tools=[VoiceAgentEndConversationSystemTool()],
    audio=VoiceAgentAudioConfig(...),
)
```

`self_deployed` means your own deployment, not a voice model that Foundry hosts for you.
The other settings decide how a call feels:

| Setting | What the caller notices |
| --- | --- |
| `greeting` | The agent speaks first, says that it's an AI, and says what it can help with. |
| `silence_duration_ms=500` | After half a second of silence, the agent takes it that they've finished, and answers. |
| `interrupt_response=True` | The agent stops talking when they talk over it. |
| `auto_truncate=True` | After an interruption, the agent remembers only what they heard. |
| `noise_reduction` | Noise around them is less likely to interrupt the agent. |
| `end_conversation` | The agent hangs up after they say goodbye. |

One more setting is for you, not for the caller: `transcription` writes down what was
said. The model doesn't read that text. It hears the audio itself, including hesitation
and tone.

Now open [`instructions.txt`](instructions.txt). It has rules that a chat prompt doesn't
need: the caller can't see anything, answers take one or two sentences, prices are words,
and nothing is a list. A list is easy to read and hard to listen to.

Create the agent:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/01-native-speech/01-first-call/create_agent.py
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/01-native-speech/01-first-call/create_agent.py
    ```

**Check:** You see a line such as `Saved voice-native-123456, version 1`. The last part of
the name is your `LAB_ID`, which keeps your agents apart from everyone else's. If you've
done the hosted agent labs, it's the same one.

## 4. Call it

**Before you call:** The agent has no tools yet. What should it say when you ask about
stock?

1. In [Foundry](https://ai.azure.com/), open your project, select **Build** > **Agents**,
   and open your `voice-native` agent.
2. Put on your headphones. In the playground, select **Start** (or **Start session**) and
   allow the microphone.
3. Wait for the greeting, then ask, "Where are your stores?"
4. Ask again, and talk over the answer.
5. Ask, "Do you have the Archive Cotton Crew Tee in ink, size medium?"
6. Say, "That's all, thanks. Bye!"

**Check:** The agent names California, New York, and Texas, stops when you talk over it,
says that it can't check stock, and hangs up after you say goodbye.

If it says that something is in stock, it made that up. Compare the reply with the
**Guardrails** section of `instructions.txt`.

## 5. Measure the wait

A call that feels slow is hard to discuss, so measure it. This script calls your agent,
plays recorded questions, and times the replies:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/call_agent.py native \
      "Where are your stores?" "Do you have an outlet?"
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/call_agent.py native `
      "Where are your stores?" "Do you have an outlet?"
    ```

Each question ends with lines like these. The numbers only show the format. Yours will
differ:

```text
You:     Do you have an outlet?
Heard:   Do you have an outlet?
Agent:   Yes, there's one in Texas.
Waited:  noticed you'd finished 0.5 s, first sound 0.8 s, answer 0.8 s
Talked:  2 s
```

- **Noticed you'd finished** is mostly the `silence_duration_ms` setting. The agent waits
  that long before it starts to answer.
- **First sound** is when the caller hears something again. This is the number that makes
  a call feel quick or slow.
- **Answer** is when the answer starts. It's the same as the first sound until the agent
  has tools to call.

The last lines show **p50** and **p90** across the questions. Half of the replies started
within the p50 time, and nine out of ten within the p90 time. Two questions aren't enough
for a p90. Add `--repeat 5` to make the same call five times.

**Check:** The last line is `RESULT: 2 of 2 questions answered`.

## 6. Change one turn-taking setting

Half a second of silence isn't always the end of a question. People pause to think:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/call_agent.py native "I'm looking for... an outlet store."
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/call_agent.py native "I'm looking for... an outlet store."
    ```

The script plays `...` as a pause of 0.7 seconds, which is longer than the agent waits.
You'll likely see `Note:    the agent took a pause for the end of your question`.

**Before you run it:** If the agent waits a full second instead, what happens to this
question? What happens to every other answer?

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/set_pause.py native 1000
    uv run python voice-agent-labs/call_agent.py native \
      "I'm looking for... an outlet store." "Where are your stores?"
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/set_pause.py native 1000
    uv run python voice-agent-labs/call_agent.py native `
      "I'm looking for... an outlet store." "Where are your stores?"
    ```

**Check:** The note is gone, and the agent notices the end of every question about half a
second later than before.

There's no right value for everyone. A quick question suits a short pause. Reading out an
order number needs a longer one. Change one setting at a time and measure again, or you
won't know what helped. Set it back so that later results are comparable:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/set_pause.py native 500
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/set_pause.py native 500
    ```

You can also change it in the portal, under the voice agent's **Advanced settings**, as
**Silence duration**.

## 7. Read the trace

A **trace** shows what happened during a call, and each **span** in it is one step. On
your agent's page, open **Traces** and select your most recent call.

1. In **Trajectories**, expand a turn. The spans show when the agent detected speech and
   when the model answered.
2. Compare that with the `Waited:` line of the same question.

**Check:** The call has a span for each turn. By default, a voice trace has the timings
but not what was said, because a call can contain personal details.

If the trace doesn't appear, wait a few minutes and refresh. You need **Log Analytics
Reader** access to see traces.

## What you learned

One model hears, thinks, and talks, so the shortest wait is the pause that tells it that
the caller has finished, plus the time to start speaking. The pause is a setting, and it's
a trade-off: too short cuts people off, and too long slows down every answer.

## References

- [Configure a voice agent](https://learn.microsoft.com/azure/foundry/agents/how-to/configure-voice-agent)
- [Voice agent best practices](https://learn.microsoft.com/azure/foundry/agents/concepts/voice-agent-best-practice)
- [Traces for voice agents](https://learn.microsoft.com/azure/foundry/agents/concepts/voice-agent-observability)
- [Turn detection sample](https://github.com/microsoft/voice-agent/tree/main/samples/turn_detection)

[Next: Lab 01.2 - Connect the store's tools](../02-connect-the-store/)

<details>
<summary>Optional: Do this lab with a coding agent</summary>

> Use the run-lab skill to guide me through `voice-agent-labs/01-native-speech/01-first-call`.
> Pause while I call the agent, and ask what I expect before each change to the pause.

</details>
