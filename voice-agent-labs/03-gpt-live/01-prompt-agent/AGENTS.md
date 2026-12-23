# Lab 03.1 - Hand work to your prompt agent: instructions for coding agents

Read the root `AGENTS.md` and this folder's `README.md`.

## Goal
- Let GPT-Live run a call while a prompt agent looks things up, change a request halfway through, and find both agents' work in one trace.

## Prerequisites and state
- Prompt agent Lab 01 is complete. Ask the learner for the agent's exact name. Don't guess it from the `LAB_ID`.
- Setup created the project connections `inventory-mcp` and `refund-policies-kb`. Both are missing if the learner opted out of the inventory apps.
- The script saves two agents: `shopping-prompt-voice-<LAB_ID>`, which looks things up, and `voice-live-prompt-<LAB_ID>`, which talks. The learner's own prompt agent isn't changed or called.
- The voice agent always uses the version of the second agent that the script saved with it.

## Settings
| Name | Secret? | Source |
|---|---|---|
| Prompt agent name | No | The learner |
| `FOUNDRY_PROJECT_ENDPOINT` | No | Setup azd environment |
| `LAB_ID` | No | Root azd environment if the learner has one; otherwise the scripts create it |
| `GPT_LIVE_DEPLOYMENT` | No | `deploy_model.py` saves it in `voice-agent-labs/.env` |

## Steps
1. Install the packages, unless another voice lab already did.
2. Ask before you run `deploy_model.py`, because it can create a deployment and reserve quota.
3. Go through the "who does what" table with `voice.txt` and `backend.txt` open. Ask which of the two agents should know the return rules. Then create both agents.
4. Get a prediction about the order question, then test the second agent in the portal before anyone calls it.
5. Start `web-page/server.py` in a separate terminal and leave it running. Ask what will be handed over, then pause for the call.
6. Ask what happens to the first lookup when the caller changes their mind, then pause for the second round.
7. Pause for the trace. Help the learner find a speech span that overlaps a `delegation` span.
8. Stop the server when the learner is done with the page.

## Human steps
- Testing the second agent in the portal.
- Calling the voice agent on the web page, with headphones and a microphone. You can't hear the call, so ask what the learner heard and what the cards show.
- Reading the trace in the portal.

## Verify
- `deploy_model.py` ends with a line that starts with `Ready:`.
- `create_agent.py` prints `Saved shopping-prompt-voice-` and then `Saved voice-live-prompt-`, each followed by the `LAB_ID` and a version.
- In the portal, both of the second agent's answers start with `[commentary]`. The tee's numbers are 33 online, 11 in New York, and $38.
- On the call, small talk creates no card. After the change of mind, the agent talks about size large: 41 online and 7 in Texas. The lookup for size small isn't stopped: its card says `Done`, but GPT-Live doesn't say its answer. A short extra card can say that it stopped, with nothing new to ask.

## Teach-back
1. Who decides that a question needs a lookup, and where would you change that?
2. Why does the second agent answer with labels, and why isn't it your own prompt agent?
3. What does interrupting the voice agent stop, and what keeps running?
4. The `delegation` span ended. What does that tell you about what the caller heard?

## Cost
- About 30 minutes. GPT-Live is billed for as long as a call lasts, including silence. The second agent uses text tokens on the existing model deployment.

## Cleanup
- The [cleanup lab](../../04-clean-up/) deletes both agents. The model deployment stays, because other people may use it.

## Known issues
| Symptom | Fix |
|---|---|
| `There's no agent named …` | Names are case-sensitive. Copy the name from **Build** > **Agents**. |
| `… isn't a prompt agent.` | It's a hosted or voice agent. Use Lab 03.2 for a hosted agent. |
| An authorization error while reading quota or deploying | Creating a deployment needs Contributor or Foundry Account Owner on the Foundry resource, and a role that reads the subscription's quota, such as Cognitive Services Usages Reader. In a shared project, ask the instructor to run `deploy_model.py` first. The learner's own run then finds that deployment. |
| `GPT_LIVE_DEPLOYMENT isn't set.` | Run `deploy_model.py gpt-live-1.2`. |
| The second agent fails with an error about `reasoning` | The learner's model never reasons. Delete the `reasoning` line in `create_agent.py`, and run it again. |
| **Prompt agent** can't be selected on the page | Run `create_agent.py`, then reload the page. |
| A card shows `invalid_delegation_result` or `result_too_large` | The answer broke the format or was too long. Make `backend.txt` stricter, and run `create_agent.py` again. |
| A card shows `approval_required` | A tool of the second agent asks for approval. Run `create_agent.py` again, which turns approvals off for its two read-only tools. |
| The first call doesn't start within a minute | Select **Call** again. The first call after a change can be slow. |
| The page can't use the microphone | Open `http://127.0.0.1:8090` in Chrome or Edge, not an address that a codespace gives you in the browser. |

## Don't
- Don't edit the learner's prompt agent or the project connections.
- Don't turn on approvals for the second agent's tools; a handoff fails when a tool asks for one.
- Don't make the page available to other computers. It uses the learner's Azure sign-in.
- Don't describe how a call sounded; you only know what the learner tells you.
