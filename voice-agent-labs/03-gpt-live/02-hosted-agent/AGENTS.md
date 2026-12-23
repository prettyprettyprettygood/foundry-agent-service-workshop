# Lab 03.2 - Hand work to your hosted agent: instructions for coding agents

Read the root `AGENTS.md` and this folder's `README.md`.

## Goal
- Let GPT-Live run a call while the learner's deployed shopping assistant looks things up, and understand what an app has to do when Foundry can't hand the question over itself.

## Prerequisites and state
- Hosted agent Lab 01.2 is complete: the root azd environment has a `LAB_ID`, and `shopping-assistant-` followed by it is active. Versions from later labs and from Lab 02.2 work too.
- The script saves one voice agent, `voice-live-hosted-<LAB_ID>`. Nothing deploys or changes the hosted agent.
- `web-page/hosted_agent.py` calls the hosted agent. The page only offers it if the root azd environment has a `LAB_ID` when the server starts.

## Settings
| Name | Secret? | Source |
|---|---|---|
| `LAB_ID` | No | Root azd environment. The voice agent's name uses the one in `voice-agent-labs/.env` instead if another voice lab saved a different one first |
| `FOUNDRY_PROJECT_ENDPOINT` | No | Setup azd environment |
| `GPT_LIVE_DEPLOYMENT` | No | `deploy_model.py` saves it in `voice-agent-labs/.env` |

## Steps
1. Install the packages, unless another voice lab already did.
2. Ask before you run `deploy_model.py`, because it can create a deployment and reserve quota. If Lab 03.1 already did, the script finds that one.
3. Create the voice agent. Ask why it doesn't contain the hosted agent's name.
4. Go through `web-page/hosted_agent.py`. Before you explain `wait_for_words()`, ask what could go wrong if the app sent the question at once.
5. Start `web-page/server.py` in a separate terminal and leave it running. If it was already running before the learner had a hosted agent, restart it. Get a prediction, then pause for the call.
6. Pause for the second round. Ask the learner to read **What this app sent** on both cards.
7. Pause for the trace. Help the learner subtract the agent's time from the card's time.
8. Stop the server when the learner is done with the page.

## Human steps
- Calling the voice agent on the web page, with headphones and a microphone. You can't hear the call, so ask what the learner heard and what the cards show.
- Reading the hosted agent's trace in the portal.

## Verify
- `deploy_model.py` ends with a line that starts with `Ready:`.
- `create_agent.py` prints `Saved voice-live-hosted-`, followed by the `LAB_ID` and a version.
- For order 1001, the answer names the Trail Daypack and sixty-nine dollars, and the card lists `lookup_order`. Asked about a return, the agent says that 23 days are left.
- After the correction, the answer is about order 1003, the Archive Cotton Crew Tee. The first card says that it stopped if the correction came within about a second; later, it says `Done` because the agent had already answered.
- The agent asks before it prepares a return, calls the result a preview, and never says that a refund was issued.

## Teach-back
1. A handoff arrives without the question. Where does the app get it from, and how does it know that it's complete?
2. Why does the second request contain only the newest lines of the conversation?
3. The caller corrected the order number while the agent was working. What did the app send next, and why both lines?
4. How much of the wait was the agent's own work, and what was the rest?

## Cost
- About 30 minutes. GPT-Live is billed for as long as a call lasts, including silence. The hosted agent uses its model and a session, as in a chat.

## Cleanup
- The [cleanup lab](../../04-clean-up/) deletes the voice agent. The hosted agent belongs to hosted agent Lab 08. The model deployment stays, because other people may use it.

## Known issues
| Symptom | Fix |
|---|---|
| `There's no agent named shopping-assistant-…` | Finish hosted agent Lab 01.2, or check that the root azd environment has the right `LAB_ID`. |
| An authorization error while reading quota or deploying | Creating a deployment needs Contributor or Foundry Account Owner on the Foundry resource, and a role that reads the subscription's quota, such as Cognitive Services Usages Reader. In a shared project, ask the instructor to run `deploy_model.py` first. The learner's own run then finds that deployment. |
| `GPT_LIVE_DEPLOYMENT isn't set.` | Run `deploy_model.py gpt-live-1.2`. |
| **Hosted agent** can't be selected on the page | Run `create_agent.py`, then restart the server and reload the page. |
| `Your hosted agent didn't finish its answer.` | Open the hosted agent's newest trace, and look for the step that failed. |
| `Your hosted agent waits for an approval, …` | The question needed a tool that asks first, such as the web search from hosted agent Lab 03.4. Take it out of `Backend tools` in `voice.txt`, and run `create_agent.py` again. |
| **What this app sent** misses the end of the question | Raise `QUIET` in `hosted_agent.py` a little, and restart the server. |
| The first question takes much longer than the next ones | The agent's sandbox was still starting. Compare the second question. |
| The page can't use the microphone | Open `http://127.0.0.1:8090` in Chrome or Edge, not an address that a codespace gives you in the browser. |

## Don't
- Don't deploy or change the hosted agent in this lab.
- Don't make the page available to other computers. It uses the learner's Azure sign-in.
- Don't describe how a call sounded; you only know what the learner tells you.
