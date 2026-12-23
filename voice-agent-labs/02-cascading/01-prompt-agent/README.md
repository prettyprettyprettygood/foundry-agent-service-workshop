# Lab 02.1 - Give your prompt agent a voice

**Prerequisite:** Your prompt agent from
[prompt agent Lab 01](../../../prompt-agent-labs/01-prompt-agent/), and the inventory apps
that setup deploys by default.

**About 30 minutes** · **Creates a voice agent** · **Leaves your prompt agent as it is**

"I want to return an item," a customer types. The assistant asks for the order number and
the reason, then writes a neat draft email with a recipient, a subject, and a body. On a
screen, that's just what they need. Now imagine someone reading it to you over the phone.

You'll create a voice agent from your prompt agent, call it, and listen for what doesn't
work. Then you'll rewrite its instructions for a caller, connect the store's tools, and
measure what each change does.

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

## 2. Create a voice agent from your prompt agent

Your prompt agent keeps answering chats. [`create_agent.py`](create_agent.py) reads its
latest version and starts a second agent, for calls, from the same parts:

```python
VoiceAgentDefinition(
    model_type="self_deployed",
    model=prompt_agent.model,  # The same deployment that answers your chats
    instructions=prompt_agent.instructions,
    rai_config=prompt_agent.rai_config,  # Its guardrail, if you assigned one
    greeting=VoiceAgentTemplateGreetingConfig(text=GREETING),
    audio=VoiceAgentAudioConfig(...),
)
```

Nothing in it says "cascading". Your model only handles text, so Foundry puts speech to
text in front of it and text to speech behind it. The `audio` settings describe both, and
when to take turns:

| Setting | What it does |
| --- | --- |
| `transcription` | Azure Speech writes down what the caller says. The model reads that text and never hears the caller. |
| `voice="en-US-AvaNeural"` | Azure Speech says the model's answer in this voice. |
| `silence_duration_ms=500` | After half a second of silence, the agent takes it that the caller has finished. |
| `interrupt_response=True` | The agent stops talking when the caller talks over it. |
| `auto_truncate=True` | After an interruption, the agent remembers only what the caller heard. |

Create it with the exact name of your prompt agent. You find the name in
[Foundry](https://ai.azure.com/) under **Build** > **Agents**. Replace
`shopping-prompt-demo` with it:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/02-cascading/01-prompt-agent/create_agent.py \
      shopping-prompt-demo
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/02-cascading/01-prompt-agent/create_agent.py `
      shopping-prompt-demo
    ```

**Check:** You see a line such as `Saved voice-prompt-123456, version 1`. The last part of
the name is your `LAB_ID`. If your prompt agent has tools, the script also says that the
copy starts without them. You connect tools in step 5.

## 3. Call it and listen

**Before you call:** Your prompt agent drafts an email with `To`, `Subject`, and `Body`.
Which part will be the hardest to listen to?

1. In Foundry, open your project, select **Build** > **Agents**, and open your
   `voice-prompt` agent.
2. Put on your headphones. In the playground, select **Start** (or **Start session**) and
   allow the microphone.
3. After the greeting, say, "I want to return an item."
4. When the agent asks, say, "It's order O R D one zero zero two. The boots don't fit."
5. Listen to the whole answer. Then try to repeat the email address from memory.

**Check:** The agent does what its instructions say: it asks for what's missing, then
drafts an email. Note what didn't work for you as a listener.

Now have the script make the same call, so that you have numbers to compare:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/call_agent.py prompt \
      "I want to return an item." \
      "It's order O R D one zero zero two. The boots don't fit."
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/call_agent.py prompt `
      "I want to return an item." `
      "It's order O R D one zero zero two. The boots don't fit."
    ```

It plays recorded questions, writes down the replies, and times them. Look at two lines
for each question:

- **`Waited:`** is how long the caller waited. **First sound** is when they hear something
  again, and **answer** is when the answer starts. These are the same until the agent has
  tools.
- **`Talked:`** is how long the agent talked. Nobody can skim a call, so this is time that
  the caller can't get back.

**Check:** The last line is `RESULT: 2 of 2 questions answered`. Keep this output for the
next step.

## 4. Write the instructions for a caller

The assistant is still the right one. Only its words are wrong. Open
[`spoken.txt`](spoken.txt) next to the
[chat instructions](../../../prompt-agent-labs/01-prompt-agent/instructions.txt) and look
for these changes:

| What changed for speech | In the chat | On a call |
| --- | --- | --- |
| The opening | "How can I help?" | Says what it can do, so callers don't start with something it can't |
| Questions | Asks for the number and the reason together | Asks for one thing at a time |
| The order number | Takes it as typed | Repeats it one digit at a time, because speech to text can get a digit wrong |
| The result | A draft email with three fields | One sentence about what to send and where |
| Its limits | Can't look up orders, send email, or give refunds | The same |

[`use_spoken_prompt.py`](use_spoken_prompt.py) saves the new instructions and greeting. It
also lets the agent hang up, and it gives speech to text the store's own words:

```python
# Names that a general speech model is likely to get wrong.
STORE_WORDS = [
    "Street Archive",
    "Archive Cotton Crew Tee",
    "Summit Waterproof Hiking Boot",
    "Trail Daypack",
]
```

The model only knows what speech to text wrote down. If a product name is wrong there, the
model answers a question that nobody asked. The script sets this list as `phrase_list`,
which tells speech to text which names to expect.

**Before you run it:** You make the same call again, with two more lines at the end. Which
`Talked:` line changes the most?

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/02-cascading/01-prompt-agent/use_spoken_prompt.py
    uv run python voice-agent-labs/call_agent.py prompt \
      "I want to return an item." \
      "It's order O R D one zero zero two. The boots don't fit." \
      "Yes, that's right." \
      "That's all, thanks. Bye!"
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/02-cascading/01-prompt-agent/use_spoken_prompt.py
    uv run python voice-agent-labs/call_agent.py prompt `
      "I want to return an item." `
      "It's order O R D one zero zero two. The boots don't fit." `
      "Yes, that's right." `
      "That's all, thanks. Bye!"
    ```

**Check:**

- The agent repeats "one, zero, zero, two" and the reason, and asks whether that's right.
- Nothing sounds like an email. After "Yes, that's right," it says what to send and where.
- The reply to the second question is shorter than before.
- After "Bye!", the script prints `Agent:   (nothing)` and then `Hung up: the agent ended
  the call`.

Why does it hang up without a word? A text model either writes words or calls a tool in
one reply, never both. When it was told to say goodbye and then hang up, it often said
goodbye and left the line open, and an open line keeps costing money. So `spoken.txt` tells
it to hang up without writing anything, and the `end_conversation` tool's description says
when to use it. The caller has already said goodbye. A speech model, as in Option 1, can
say goodbye and hang up in the same reply.

Call it in the playground too. Read out a wrong order number, and correct it when the
agent repeats it.

You now have two sets of instructions for one assistant. When a rule changes, such as what
the assistant may promise, change it in both.

## 5. Connect the store's tools

So far, the agent has to guess or give up when a caller asks, "Do you have it in medium?"
The platform team's **Toolbox** has tools for products, stock, and return policies in one
place. Setup created it for the workshop, and
[prompt agent Lab 02.5](../../../prompt-agent-labs/02-tools-and-skills/05-toolbox/) connects
it to a chat. [`connect_toolbox.py`](connect_toolbox.py) adds it to your voice agent:

```python
definition.tools = [
    VoiceAgentToolboxTool(
        toolbox_name=toolbox.name, toolbox_version=toolbox.default_version
    ),
    VoiceAgentEndConversationSystemTool(),
]
# Fixed phrases, so nothing has to write them while the caller waits.
definition.interim_response = VoiceAgentStaticInterimResponseConfig(
    triggers=["tool"],
    texts=["Let me check that.", "One moment.", "I'm looking that up."],
    latency_threshold_ms=timedelta(milliseconds=500),
)
```

- **The version is fixed.** When the platform team publishes a new Toolbox version, your
  agent keeps this one until you run the script again.
- **There's no approval step.** A caller has nothing to click, and every tool in this
  Toolbox only reads.
- **`interim_response` fills the silence while a tool works.** The phrases are fixed, so
  they don't make the caller wait for a model to write them. None of them says that
  something is done, because nothing is yet.

If you add a tool to a voice agent in the portal, you choose between separate tools and
one Toolbox. This script has both, because the agent also needs `end_conversation` to hang
up.

The instructions have to know about the tools, so they change once more. Press Q to close
the comparison if it fills the screen:

=== "macOS / Linux (bash)"

    ```bash
    git diff --no-index voice-agent-labs/02-cascading/01-prompt-agent/spoken.txt \
      voice-agent-labs/02-cascading/01-prompt-agent/spoken-with-tools.txt
    ```

=== "Windows (PowerShell)"

    ```powershell
    git diff --no-index voice-agent-labs/02-cascading/01-prompt-agent/spoken.txt `
      voice-agent-labs/02-cascading/01-prompt-agent/spoken-with-tools.txt
    ```

Find the rule about announcing a lookup. The caller already hears "Let me check that," so
the model shouldn't say it again.

**Before you ask:** Which question needs the most tool calls? Which one can't the agent
answer?

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/02-cascading/01-prompt-agent/connect_toolbox.py
    uv run python voice-agent-labs/call_agent.py prompt \
      "Do you have the Archive Cotton Crew Tee in ink, size medium? How much is it?" \
      "I bought an unused scarf with tags at a Street Archive outlet on November tenth, twenty twenty-six. Today is December first, twenty twenty-six. What's my last day to return it?" \
      "Does Florida law give me extra rights to return an online order?"
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/02-cascading/01-prompt-agent/connect_toolbox.py
    uv run python voice-agent-labs/call_agent.py prompt `
      "Do you have the Archive Cotton Crew Tee in ink, size medium? How much is it?" `
      "I bought an unused scarf with tags at a Street Archive outlet on November tenth, twenty twenty-six. Today is December first, twenty twenty-six. What's my last day to return it?" `
      "Does Florida law give me extra rights to return an online order?"
    ```

**Check:**

- Each lookup has a `Tool:` line. The agent finds 33 units online and 11 in New York, and
  says thirty-eight dollars.
- The last day to return the scarf is January 31, 2027.
- For Florida, the agent says that the policies don't give a Florida rule, and it doesn't
  make one up.
- **First sound** and **answer** are now apart. The first sound is the short phrase, and
  the answer comes once the tools are done.

## 6. Find the slowest step

A **trace** shows what happened during a call, and each **span** in it is one step. A
cascade has more steps than a single speech model, and the trace times each of them.

**Before you open it:** Which step takes the longest: speech to text, the model, the
tools, or text to speech?

On your agent's page, open **Traces** and select your most recent call. In
**Trajectories**, expand the turn about the tee. By default, the trace doesn't record what
was said or looked up. For that, use the script's output.

**Check:** You can name the slowest step. You also see that the model ran more than once,
because it reads every tool result before it decides what to do next.

If the trace doesn't appear, wait a few minutes and refresh. You need **Log Analytics
Reader** access to see traces.

Now you know where to start:

| If this takes the longest | Try this |
| --- | --- |
| The model, even without tools | A faster text model. In the portal, the **AI model** menu shows an approximate latency for most models. |
| The model, several times in one turn | A tool that answers the whole question in one call. |
| A tool | A quicker source, or less data in the result. |
| The pause before anything starts | A shorter pause, such as `voice-agent-labs/set_pause.py prompt 400`. If it's too short, the agent cuts people off. |

Models such as `gpt-6-luna` also think before they answer unless they're told not to. That
helps in a chat, but a caller hears it as silence. A voice agent has no setting for it, so
measuring is how you find out. If you write the agent's code yourself, you can turn it off,
and [Lab 02.2](../02-hosted-agent/) does.

## What you learned

Your model and your rules work on a call, but words written for a screen don't. In a
cascade, you can look at every step on its own and improve the one that's slow or wrong.
Keeping it to one model means that the caller only waits for one.

## References

- [Configure a voice agent](https://learn.microsoft.com/azure/foundry/agents/how-to/configure-voice-agent)
- [Optimize voice agent instructions](https://learn.microsoft.com/azure/foundry/agents/how-to/optimize-voice-agent-instructions)
- [Traces for voice agents](https://learn.microsoft.com/azure/foundry/agents/concepts/voice-agent-observability)
- [Voice agent tools sample](https://github.com/microsoft-foundry/foundry-samples/blob/main/samples/python/voice-agents/voice_agent_with_tools.py)

If you don't have a hosted agent, you've finished Option 2. To compare it with the others,
[choose another option](../../), or continue with [Lab 04 - Clean up](../../04-clean-up/).

[Next: Lab 02.2 - Give your hosted agent a voice](../02-hosted-agent/)

<details>
<summary>Optional: Do this lab with a coding agent</summary>

> Use the run-lab skill to guide me through `voice-agent-labs/02-cascading/01-prompt-agent`.
> Ask me for my prompt agent's name. Pause while I call the agent, and ask what I heard
> before you explain what's wrong with it.

</details>
