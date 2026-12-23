# Lab 02 - Cascading with your own agent

**Prerequisite:** [Getting ready](../../getting-started/), and your agent from either
[prompt agent Lab 01](../../prompt-agent-labs/01-prompt-agent/) or
[hosted agent Lab 01.2](../../hosted-agent-labs/01-hosted-agent/02-deploy-to-foundry-agents/).

**Option 2 of 3** · **30 to 40 minutes per path** · **Two paths**

The store already has an assistant. Customers chat with it, and it does its job well. Now
the store wants it to answer the phone too. Putting a voice in front of it takes a few
minutes. Then a customer asks about a return, and the assistant reads a draft email out
loud, from "To" to "Subject" to the last period.

In this lab, you'll give the agent that you already have a voice, and then make it good
to listen to. The technique is called **cascading**, because each step feeds the next:

1. **Speech to text** writes down what the caller said.
2. **A text model** reads that and writes an answer. It's the model that your agent
   already uses.
3. **Text to speech** says the answer out loud.

You keep your model, your rules, and your tools, and you choose the voice. You can also
check each step on its own when something goes wrong. In return, every step adds a little
time, and the model never hears the caller's tone.

## How the pieces connect

| Step | Prompt agent path | Hosted agent path |
| --- | --- | --- |
| Speech to text | Azure Speech | Azure Speech |
| Who answers | A voice agent with its own copy of your prompt agent's model and instructions | Your own code, in the container that you already deployed |
| Tools | The platform team's Toolbox, which reaches the store with the project identity | The two order tools in your code |
| Text to speech | The Azure voice `en-US-AvaNeural` | The same voice |
| Your chats | Nothing changes. The prompt agent isn't touched. | Nothing changes. One container serves chats and calls. |

The paths differ in who answers because the agents do. A hosted agent is your code, so it
can learn to take calls itself. A prompt agent has no code to change, so you create a
voice agent that starts from the same model and instructions.

In both, **one model** stands between the question and the answer. A voice agent could
also ask your agent for help during a call, which is called a **delegate subagent**. Then
two models take turns: one hears the question and passes it on, and your agent answers
it. The caller waits for both. [Lab 03](../03-gpt-live/) uses delegation with a model that
keeps talking in the meantime.

## What you'll do

Choose the path for the agent that you have. You can also do both, in any order.

- **[Prompt agent path](01-prompt-agent/):** Create a voice agent from your prompt agent,
  call it, and hear what doesn't work. Then rewrite its instructions for a caller, connect
  the Toolbox, and fill the silence while a tool works.
- **[Hosted agent path](02-hosted-agent/):** Add the voice protocol to your container. Give
  calls their own instructions, skip the thinking that callers would have to wait for, and
  handle interruptions.

## Before you start

- Have one of the two agents ready. You need its exact name for the prompt agent path.
- The prompt agent path also needs the inventory apps, which
  [setup](../../getting-started/03-setting-up-foundry/) deploys by default. If you opted
  out of them, complete that setup before continuing.
- Check your project's region. Voice agents work in every region that setup offers, except
  Poland Central, Spain Central, and UK West.
- Have a microphone and headphones ready.
- Run every command from the repository root.

> [!NOTE]
> You pay for each call's text, on the model deployment that you already have, and for
> turning speech into text and back. The hosted agent path also deploys a new version of
> your agent. [Lab 04 - Clean up](../04-clean-up/) removes what you created.

## References

- [Choose how to reuse your existing agent](https://learn.microsoft.com/azure/foundry/agents/how-to/migrate-from-voice-live#choose-how-to-reuse-your-existing-agent)
- [Voice agent best practices](https://learn.microsoft.com/azure/foundry/agents/concepts/voice-agent-best-practice)
- [Voice agent samples](https://github.com/microsoft/voice-agent)
- [Workshop security and identity boundaries](../../docs/security.md)

[Next: Lab 02.1 - Give your prompt agent a voice](01-prompt-agent/)
