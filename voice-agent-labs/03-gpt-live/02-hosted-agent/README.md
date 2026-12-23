# Lab 03.2 - Hand work to your hosted agent

**Prerequisite:** The shopping assistant that you deployed in
[hosted agent Lab 01.2](../../../hosted-agent-labs/01-hosted-agent/02-deploy-to-foundry-agents/).

**About 30 minutes** · **Deploys a voice model and creates a voice agent** · **Leaves your hosted agent as it is**

"My order number is one zero... hang on, let me find the email... zero one." On a call, a
question arrives in pieces, and people correct themselves halfway through. The shopping
assistant that you deployed has never had to deal with that. It expects a complete
message, as in a chat.

In this lab, GPT-Live talks with the caller, and a small app stands between the two. It
turns the conversation into messages for your agent, and gives GPT-Live the answers. For a
prompt agent, Foundry does that itself. For a hosted agent, your own code does, so you
decide what your agent gets to see and what the caller gets to hear.

You'll read how the app works, and call it. Then you'll correct an order number while your
agent is looking it up, and find out where the time goes.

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

A voice agent can use GPT-Live only from a deployment in your own project. Create one, or
let the script find the one from Lab 03.1:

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

## 3. Create the voice agent

[`create_agent.py`](create_agent.py) creates an agent that has no tools and has never heard
of your hosted agent. It only knows that something else looks things up:

```python
# Foundry can't pass the work to a hosted agent, so the app on the call does it.
delegation=VoiceAgentLiveClientDelegation(),
```

**Delegation** means that GPT-Live hands over a question and keeps talking in the meantime.
With **client** delegation, the question goes to the program that made the call.

[`voice.txt`](voice.txt) tells the agent how to hold a conversation, and when to hand over
a question. Other voice agents have a setting for how long a pause has to be before they
answer. A GPT-Live agent has none, so you describe what you want in words. That matters
most for order numbers, because people read them out in pieces:

```text
Order numbers have four digits. Wait for all four, even if the caller pauses between
them. When you say an order number, say one digit at a time.
```

Under `Backend tools`, the text also says what your agent can do: look up an order, and
prepare a preview of a return. If you added tools in later hosted agent labs, GPT-Live only
hands over questions about them after you change three parts of the text:

- `Backend tools`: say what each new tool does.
- `Delegate to the backend when`: add the questions that need it.
- `Limits`: delete what's no longer true, such as that the agent can't check stock.

Leave out the web search from
[Lab 03.4](../../../hosted-agent-labs/03-tools-toolbox/04-toolbox/). Your agent asks for
approval before it searches, and a caller has nothing to click.

Create the voice agent. The script finds your hosted agent by itself:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/03-gpt-live/02-hosted-agent/create_agent.py
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/03-gpt-live/02-hosted-agent/create_agent.py
    ```

**Check:** You see `Saved voice-live-hosted-123456, version 1`. The last part of the name is
your `LAB_ID`. If you did a voice lab before you deployed your hosted agent, that agent's
name ends in another number. That's fine, because the app looks up both names.

## 4. Read what the app does

When GPT-Live hands something over, the app gets an event. From there,
[`hosted_agent.py`](../web-page/hosted_agent.py) takes over.

**It waits for the whole question.** The event says that there's something to do, but not
what. The app finds that in the transcript, which it receives during the call. The caller's
last words can arrive after the event, so the app waits until nothing new has come in for
0.6 seconds. It never waits longer than 3 seconds.

```python
while not self.caller_spoke() or time.monotonic() - self.heard_at < QUIET:
    await asyncio.sleep(0.05)
```

**It tells your agent that this is a call.** Your agent was written for chats. So before
the first question, the app sends [`backend.txt`](backend.txt) as a `developer` message,
which is an instruction from the app and not from the customer. That way, your agent can
learn how callers talk without a new deployment:

```text
- An order number is ORD- and four digits. Callers say it in pieces, such as "one zero
  zero one". Look that up as ORD-1001.
- Look up an order right away, without asking the caller to confirm the number first.
  Say the number in your answer, so the caller can correct it.
```

**It passes on each sentence as soon as it's complete.** GPT-Live can start to answer while
your agent is still writing:

```python
for sentence in sentences:
    await self.say(delegation_id, sentence)
```

**It gets your agent ready during the greeting.** A hosted agent runs in a sandbox, which
takes a moment to start. The app doesn't wait for the first question to start it.

## 5. Call it

The app comes with a web page that shows the conversation next to your agent's work. Start
it, and leave it running. If it's still running from Lab 03.1, just reload the page.

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/03-gpt-live/web-page/server.py
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/03-gpt-live/web-page/server.py
    ```

When the terminal says `Running on http://127.0.0.1:8090`, open that address in Chrome or
Edge. If you can't choose **Hosted agent** there, stop the app with Ctrl+C, and start it
again.

**Before you call:** You'll ask two questions about the same order. Your agent remembers
the first one. So what does the app have to send the second time?

1. Put on your headphones. Choose **Hosted agent**, select **Call**, and allow the
   microphone. The first call to a new voice agent can take a minute.
2. After the greeting, ask, "What did I buy in order one zero zero one, and how much did I
   pay?"
3. After the answer, ask, "Can I still return it?"
4. Go through with it. When the agent asks, say, "It's too small. I haven't used it, and
   the tags are still on." Then confirm that you want the return.

**Check:**

- You hear about the Trail Daypack for sixty-nine dollars. The first card under
  **Handoffs to your agent** lists `lookup_order`.
- You have 23 days left to return it.
- The agent asks you before it prepares the return. Then it says that this is only a
  preview: nothing was submitted, and no refund was issued.

Compare **What this app sent** on the first two cards. The first one has everything that
was said up to your question, even the greeting. The second one only has what's new: what
GPT-Live told you, and what you asked next. Your agent remembers the rest.

## 6. Change your mind

**Before you try it:** You correct an order number while your agent is looking it up. What
should the app send next: only the correction, or more?

1. Ask, "What did I buy in order one zero zero two?"
2. Before you hear the answer, say, "Sorry, I meant one zero zero three."

**Check:** One card says `Stopped after …, before it was done.`, and a new one appears. You
hear about the Archive Cotton Crew Tee, which is order 1003.

If the first card says `Done`, you were too late: your agent had already answered. GPT-Live
still tells you only about order 1003. To see a card stop, hang up, call again, and correct
yourself right after you've said the number.

Now read **What this app sent** on the new card. It has your question and your correction.
The app continues from the last answer that your agent finished. Without the question,
"Sorry, I meant one zero zero three" wouldn't make sense to your agent.

The app can drop a request, but it can't undo what a tool has already done. That doesn't
matter for a lookup. If your agent books or refunds, make each action safe to repeat.

Select **Hang up**, but leave the page open. You need the times on its cards next.

## 7. See where the time goes

A card says when the answer started and when it was done, counted from the moment when
GPT-Live handed over the question. That includes the wait for the caller's last words, the
trip to your agent and back, and your agent's own work. Your agent's trace only shows its
own work.

**Before you open it:** How much of the time on the card is your agent's own work?

1. Choose a card that isn't about a stopped request, and note its `Done after` time.
2. In [Foundry](https://ai.azure.com/), open your project, select **Build** > **Agents**,
   and open your `shopping-assistant` agent.
3. Open **Traces**, and select the trace of that question. Each question has its own.
4. In **Trajectories**, note how long the whole request took. Then find its longest step.

**Check:** The trace is shorter than the time on the card. The difference is the wait for
the caller's last words, plus the trip to your agent and back.

If the trace doesn't appear, wait a few minutes and refresh. You need **Log Analytics
Reader** access to see traces. If only the tool span is missing, your agent isn't allowed
to send it yet.
[Let the agent send its tool spans](../../../hosted-agent-labs/02-observability-and-evals/01-observability/#let-the-agent-send-its-tool-spans)
fixes that once for all versions.

| If this takes the longest | Try this |
| --- | --- |
| The model | Less thinking. Your agent thinks as long as it does in a chat, which matters less here because GPT-Live keeps talking. If it's still too slow, set the effort in your agent's `main.py`, as [Lab 02.2](../../02-cascading/02-hosted-agent/) does for calls. |
| A tool | A quicker source, or less data in the result. |
| The part outside the trace | A smaller `QUIET` in `hosted_agent.py`, which shortens the wait for the caller's last words. If it's too small, your agent gets half a question. |
| Only the first question of a call | An earlier start of the sandbox, such as when someone opens the page. |

When you're done, press Ctrl+C in the terminal to stop the app. It uses your own Azure
sign-in, so it's only meant for your computer. An app for customers has to sign them in
first, as the web chat in [hosted agent Lab 06](../../../hosted-agent-labs/06-user-interface/)
does.

## What you learned

Foundry can't hand a question to a hosted agent, so an app on the call does it. The app
works out what the caller asked, sends what your agent doesn't know yet, and passes each
sentence of the answer on. In return, your agent stays as it is, and your code sees
everything that goes in and comes out.

## References

- [Use client delegation](https://learn.microsoft.com/azure/foundry/agents/how-to/gpt-live-integration#use-client-delegation)
- [Delegate work in GPT-Live](https://learn.microsoft.com/azure/foundry/openai/how-to/gpt-live-delegation)
- [Client delegation sample](https://github.com/microsoft/voice-agent/blob/main/samples/gpt_live/python/client_delegation.py)

You've finished Option 3. To compare it with the others, [choose another option](../../).

[Next: Lab 04 - Clean up](../../04-clean-up/)

<details>
<summary>Optional: Do this lab with a coding agent</summary>

> Use the run-lab skill to guide me through `voice-agent-labs/03-gpt-live/02-hosted-agent`.
> Walk me through `hosted_agent.py` before I call. Pause while I make the call, and ask what
> I expect before I correct the order number.

</details>
