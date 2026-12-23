# Lab 03 - GPT-Live with your own agent

**Prerequisite:** [Getting ready](../../getting-started/), and your agent from either
[prompt agent Lab 01](../../prompt-agent-labs/01-prompt-agent/) or
[hosted agent Lab 01.2](../../hosted-agent-labs/01-hosted-agent/02-deploy-to-foundry-agents/).

**Option 3 of 3** · **About 30 minutes per path** · **Two paths**

You ask for a tee in medium, and the salesperson sends a colleague to check the stockroom.
Meanwhile, the two of you keep talking. You mention that it's a gift, you change your mind
about the size, and the answer reaches you as soon as the colleague is back.

A voice agent usually takes turns instead: it listens, then it works, then it speaks.
**GPT-Live** listens and speaks at the same time. It runs the conversation and leaves the
work to another agent, which is called **delegation**. That other agent can be one that
you already have.

In this lab, you'll put GPT-Live in front of your own agent. You'll keep talking while
your agent works, change your mind halfway through, and watch what gets handed over and
when.

## How the pieces connect

| | Prompt agent path | Hosted agent path |
| --- | --- | --- |
| Who talks | Your `gpt-live-1.2` deployment | The same |
| Who looks things up | A second agent with your prompt agent's model, plus the store's inventory and return policies | The shopping assistant that you deployed, with its two order tools |
| Who hands the question over | Foundry | The app that's on the call |
| What that takes | Your agent answers in a fixed format, which says what to tell the caller now and what to keep in mind | The app waits about half a second to be sure that it has the whole question. Your agent answers as it always does. |
| Works for phone calls | Yes | No, because a phone call has no app on it |

The paths differ because Foundry can hand a question only to a prompt agent. For a hosted
agent, the app that's on the call does it. That's more to build, but your own code sees
every question before your agent does, and every answer before the caller does.

## What you'll do

Choose the path for the agent that you have. You can also do both, in any order.

- **[Prompt agent path](01-prompt-agent/):** Create an agent that looks things up in the
  store's inventory and return policies, and let Foundry hand it the questions. Then talk
  while it works, interrupt it, and read the trace.
- **[Hosted agent path](02-hosted-agent/):** Let a small app hand the questions to the
  agent that you deployed. See how it finds out what the caller asked, and where the time
  goes.

Both paths use the same web page, which shows the conversation next to the work. If you do
both, you can switch between your two agents before each call.

## Before you start

- Have one of the two agents ready. You need its exact name for the prompt agent path.
- The prompt agent path also needs the inventory apps, which
  [setup](../../getting-started/03-setting-up-foundry/) deploys by default. If you opted
  out of them, complete that setup before continuing.
- Check that your project's region offers `gpt-live-1.2`. The
  [voice agent labs overview](../#before-you-begin) lists the regions.
- Have a microphone and headphones ready, and use Chrome or Edge.
- If you work in GitHub Codespaces, open the codespace in VS Code on your computer. The web
  page only works on `localhost`, and VS Code forwards it there.
- Run every command from the repository root.

> [!NOTE]
> GPT-Live in voice agents is in preview. You pay for as long as a call lasts, including
> silence and the time that your agent works, plus your agent's usual model use. The web
> page ends a forgotten call after 10 minutes. [Lab 04 - Clean up](../04-clean-up/) removes
> what you created.

## References

- [Use GPT-Live in a voice agent (preview)](https://learn.microsoft.com/azure/foundry/agents/how-to/gpt-live-integration)
- [What is GPT-Live?](https://learn.microsoft.com/azure/foundry/openai/concepts/gpt-live)
- [GPT-Live voice agent samples](https://github.com/microsoft/voice-agent/tree/main/samples/gpt_live)
- [Workshop security and identity boundaries](../../docs/security.md)

[Next: Lab 03.1 - Hand work to your prompt agent](01-prompt-agent/)
