# Voice agent labs

Let customers talk to the Shopping Assistant. There are three ways to build that, and
each one is a complete lab. Start with the one closest to what you want to build, after
you complete the [shared setup](../getting-started/).

| Lab | What you'll build | Choose it when | What it needs |
| --- | --- | --- | --- |
| [01 · Native speech](01-native-speech/) | One speech model listens, thinks, and talks. It checks stock, return rules, and orders through MCP servers. | You're building a new agent and want quick, natural replies. | A voice model, which the lab deploys |
| [02 · Cascading with your own agent](02-cascading/) | Speech becomes text, your own agent or its model answers, and the answer becomes speech. | You already have an agent, a text model, or a voice that you want to keep. | Your agent from [prompt agent Lab 01](../prompt-agent-labs/01-prompt-agent/) or [hosted agent Lab 01.2](../hosted-agent-labs/01-hosted-agent/02-deploy-to-foundry-agents/) |
| [03 · GPT-Live with your own agent](03-gpt-live/) | GPT-Live keeps the conversation going while your own agent does the work. | Answers take a while, and callers shouldn't wait in silence. | A voice model, which the lab deploys, and one of the same two agents |
| [04 · Clean up](04-clean-up/) | Nothing new. A script lists what you created in these labs, and deletes it when you say so. | You're done with the labs you chose. | The copy of the repository that you worked in |

## Before you begin

- **A microphone and headphones.** With speakers, the agent can hear itself and stop
  talking.
- **Chrome or Edge.** Lab 03 needs one of them for its web page.
- **A computer other than an Intel Mac.** A package that the scripts need has no version
  for it. Use a Linux or Windows environment instead; see
  [macOS on Intel](../getting-started/01-prerequisites/#macos-on-intel).
- **A region with voice models, for Labs 01 and 03.** In December 2026, these were
  Canada Central, Central US, East US 2, France Central, South India, Sweden Central,
  UAE North, and West US 3.
  [Region availability](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability)
  shows what has changed since then. Look for `gpt-realtime-2.1` and `gpt-live-1.2`. A new
  version can take a while to appear there.

If your project is in another region, choose Lab 02, which uses the text model you
already have. Voice agents work in every region that setup offers, except Poland Central,
Spain Central, and UK West.
