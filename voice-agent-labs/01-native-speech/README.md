# Lab 01 - Native speech

**Prerequisite:** [Getting ready](../../getting-started/).

**Option 1 of 3** · **About 1 hour 20 minutes** · **Three parts**

"Do you have the crew tee in ink, size medium?" a customer asks over the phone. They
can't see that the assistant is looking it up. They notice how long the line stays
quiet, whether the assistant stops when they interrupt, and whether they understood the
answer the first time.

In this lab, you'll build a voice agent in which **one model does everything**.
`gpt-realtime-2.1` hears the caller, works out what they need, calls the tools, and
talks. No text model or separate voice sits between the question and the answer, so
there's less to wait for. You deploy the model yourself, in your own project.

You start with an agent that can only talk. Next, you connect it to the store's
inventory and return policies. Then you build and deploy an MCP server of your own that
looks up orders, and give it to a specialist inside the same voice agent.

## How the pieces connect

| Source | Added in | What it gives the agent | How it authenticates |
| --- | --- | --- | --- |
| Your `gpt-realtime-2.1` deployment | Part 1 | Hearing, thinking, and speaking | Foundry calls the deployment in your own project |
| Inventory MCP server | Part 2 | Products, prices, and stock by location | Connection `inventory-mcp`, project identity |
| Refund policies in Foundry IQ | Part 2 | Return windows and exceptions from five policy PDFs | Connection `refund-policies-kb`, project identity |
| Orders MCP server, which you build | Part 3 | What was ordered, and how many days are left to return it | Your own connection, project identity |

The voice agent calls these MCP servers itself during the call. There's no app of yours
in between, and the agent holds no keys. Each tool names a **project connection**, which
knows the server's address and how to sign in. Setup created the first two. In Part 3,
you create one yourself and see what's inside it.

None of these sources can change an order or issue a refund, so the worst that a
misheard word can cause is a wrong lookup.

## What you'll do

1. **[Part 1 - Make your first call](01-first-call/):** Deploy the voice model, create a
   voice agent, and talk to it. Then measure how long callers wait, and change one
   turn-taking setting to see its effect.
2. **[Part 2 - Connect the store's tools](02-connect-the-store/):** Explore the inventory
   MCP server, connect it and the return policies, and see where the time goes when the
   agent looks something up.
3. **[Part 3 - Add an orders specialist](03-orders-specialist/):** Read, run, and deploy
   an orders MCP server, connect it to your project, and hand orders to an inline agent
   (preview).

## Before you start

- Complete [Setting up Foundry](../../getting-started/03-setting-up-foundry/) with the
  inventory apps, which is the default.
- Check that your project's region offers `gpt-realtime-2.1`. The
  [voice agent labs overview](../#before-you-begin) lists the regions.
- Have a microphone and headphones ready.
- Run every command from the repository root.

> [!NOTE]
> You pay for the audio and text of each call. The model deployment costs nothing while
> it's idle. Part 3 adds a small container app that stops when nobody calls it.
> [Lab 04 - Clean up](../04-clean-up/) removes what you created.

## References

- [Voice agent best practices](https://learn.microsoft.com/azure/foundry/agents/concepts/voice-agent-best-practice)
- [Voice agent samples](https://github.com/microsoft/voice-agent)
- [Workshop security and identity boundaries](../../docs/security.md)

[Next: Part 1 - Make your first call](01-first-call/)
