# Lab 02.2 - Give your hosted agent a voice: instructions for coding agents

Read the root `AGENTS.md` and this folder's `README.md`.

## Goal
- Let the deployed shopping assistant answer calls as well as chats from one container, and understand what the code does differently for a caller: spoken instructions, no reasoning, a phrase while a tool works, and clean interruptions.

## Prerequisites and state
- Hosted agent Lab 01.2 is complete: the root `azure.yaml` and azd environment exist, and `shopping-assistant-` followed by the `LAB_ID` is active.
- This version has only the two order tools. If the learner finished later hosted agent labs, tell them before you deploy. Step 8 brings their own version back.
- `.azure/before-voice.yaml` is the learner's original `azure.yaml`. Don't overwrite or delete it.
- The voice agent always uses the newest version of the hosted agent, so you don't need to create it again after a deployment.

## Settings
| Name | Secret? | Source |
|---|---|---|
| `LAB_ID` | No | Root azd environment. The voice agent's name uses the one in `voice-agent-labs/.env` instead if another voice lab saved a different one first |
| `FOUNDRY_PROJECT_ENDPOINT` | No | Setup azd environment |

## Steps
1. Install the packages, unless another voice lab already did.
2. Go through the changes with `voice.py` and `main.py` open. Before you explain `stop()`, ask what should happen to a running tool when the caller interrupts.
3. Run the README's command to change `azure.yaml`. Don't edit the file by hand. Check the spelling of `voice_conversation_engine` in the comparison, because `doctor` doesn't.
4. Start the agent in one terminal and run `try_voice.py` in another. Get a prediction before `--interrupt`. Check that the chat still works, then stop the server.
5. Ask before `azd deploy "$agent_name"`. Deploy only that service. Don't run `azd up`, `azd ai agent init`, or `azd provision`.
6. Create the voice agent, then pause for the call.
7. Pause for the trace. Help the learner name the slowest step before they pick a change.
8. Ask whether the learner is done calling before you go back to their own version. Calls stop working after that.

## Human steps
- Calling the agent in the portal, with headphones and a microphone. You can't hear the call, so ask what the learner heard.
- Reading the traces in the portal.

## Verify
- `try_voice.py` prints a short phrase first. The answer names the Trail Daypack and sixty-nine dollars.
- After `--interrupt`, the agent doesn't claim that it already said the part after `Stopped:`.
- The local chat still names the Trail Daypack and $69.
- `azd ai agent endpoint show` has an address for `voice_conversation_engine` after step 5, and none after step 8.
- The agent asks before it prepares the return, calls the result a preview, and never says that a refund was issued.

## Teach-back
1. What does the voice service do on a call, and what does your code do?
2. Why does the voice version skip reasoning and the checkpointer?
3. A caller talks over the answer. What goes into the conversation, and why not the whole answer?
4. Why does the agent ask before `create_return`, but not before `lookup_order`?

## Cost
- About 40 minutes. It deploys a new version of the learner's agent. Calls use the model, speech to text, and text to speech.

## Cleanup
- The [cleanup lab](../../04-clean-up/) deletes the voice agent. The hosted agent belongs to hosted agent Lab 08. Delete it only after the voice agent that uses it.

## Known issues
| Symptom | Fix |
|---|---|
| `Nothing answered on port 8088.` | Start the agent in the other terminal, and wait for `Running on`. |
| `The agent on port 8088 can't take calls.` | `azure.yaml` points at another folder. Repeat step 3 and start the agent again. |
| `… can't take calls yet. Deploy this lab's code first.` | The active version comes from another folder. Check `azure.yaml`, then deploy again. |
| `the agent definition declares multiple protocols` | Add `--protocol responses` to `azd ai agent invoke --local`. Calls to the deployed agent don't need it. |
| `preview feature "agents.voice" is disabled` | The azd extension is too old. See the [prerequisites](../../../getting-started/01-prerequisites/). |
| Chats work, but every call fails | Check for `voice_conversation_engine` in step 5's last output. If it's there, the region might not support this route yet. |
| The call stays open after the caller says goodbye | Expected. The code has no tool to end a call, so the learner ends it in the playground. |
| Every answer on a call is an apology, and the log says that `none` or `reasoning.effort` isn't supported | The learner's model isn't `gpt-6-luna`. In `main.py`, use the lowest effort that it accepts, or delete the setting if it never reasons. |
| Tool spans are missing | The agent's identity needs **Monitoring Metrics Publisher**. Hosted agent Lab 02.1 explains it. Ask before assigning a role. |

## Don't
- Don't create another hosted agent, or change the code of earlier labs.
- Don't open the local server to other computers or websites. It has no sign-in and uses the learner's Azure credentials.
- Don't describe how a call sounded; you only have the scripts' output.
