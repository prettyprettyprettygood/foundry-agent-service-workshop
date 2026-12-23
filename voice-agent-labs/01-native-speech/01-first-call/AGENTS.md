# Lab 01.1 - Make your first call: instructions for coding agents

Read the root `AGENTS.md` and this folder's `README.md`.

## Goal
- Deploy `gpt-realtime-2.1`, create a voice agent that uses it for everything, and see how one turn-taking setting changes the wait.

## Prerequisites and state
- Shared setup is complete, and the project's region offers `gpt-realtime-2.1`. The track's `README.md` lists the regions.
- Run every command from the repository root. The scripts read setup's azd environment themselves, so don't copy values.
- The scripts save `LAB_ID` and `REALTIME_DEPLOYMENT` in `voice-agent-labs/.env`. Report settings as set or missing. Don't print the file.

## Settings
| Name | Secret? | Source |
|---|---|---|
| `FOUNDRY_PROJECT_ENDPOINT`, `AZURE_AI_PROJECT_ID` | No | Setup azd environment |
| `LAB_ID` | No | Root azd environment if the learner has one; otherwise the scripts create it |
| `REALTIME_DEPLOYMENT` | No | `deploy_model.py` |

## Steps
1. Install the packages. Explain what a speech-to-speech model replaces.
2. Say that the next script can create a model deployment and reserve quota. Ask before running it.
3. Walk through the settings table and `instructions.txt`. Ask which rules a chat prompt wouldn't need. Then create the agent.
4. Ask what the agent should say about stock, then pause for the call.
5. Measure two questions, and explain the three numbers with the learner's own output.
6. Get a prediction for both effects before changing the pause to 1000. Measure again, then set it back to 500.
7. Pause for the trace.

## Human steps
- Calling the agent in the portal, with headphones and a microphone. You can't hear the call, so ask what the learner heard.
- Reading the trace in the portal.

## Verify
- `deploy_model.py` ends with `Ready: gpt-realtime-2.1`, and `create_agent.py` prints `Saved voice-native-` followed by the `LAB_ID`.
- `call_agent.py` ends with `RESULT: 2 of 2 questions answered` and exit code 0. Wording and times vary, so don't treat them as pass or fail.
- After step 6, the last saved version uses 500 ms again.

## Teach-back
1. What is the agent waiting for during the half second after the caller stops talking?
2. The model doesn't read the transcript. Who is it for?
3. When would you choose a longer pause, and what does every other question pay for it?

## Cost
- About 25 minutes. An idle deployment is free but reserves quota. Calls use audio tokens. Azure Speech creates the audio of each new question once, and the script keeps it in `voice-agent-labs/.audio/`.

## Cleanup
- Keep the agent and the deployment for Lab 01.2. The [cleanup lab](../../04-clean-up/) covers both.

## Known issues
| Symptom | Fix |
|---|---|
| `Your project's region doesn't offer gpt-realtime-2.1` | Choose Lab 02, or use a workshop environment in a listed region. |
| `Your subscription has no gpt-realtime-2.1 quota left` | Ask for more quota, or have the learner choose Lab 02. Don't delete someone else's deployment. |
| An authorization error while reading quota or deploying | Creating a deployment needs Contributor or Foundry Account Owner on the Foundry resource, and a role that reads the subscription's quota, such as Cognitive Services Usages Reader. In a shared project, ask the instructor to run `deploy_model.py` first. The learner's own run then finds that deployment. |
| The first call to a new agent doesn't start within a minute | Run it again once. |
| No `Note:` line in step 6 | Timing varies. Run it again before drawing a conclusion. |

## Don't
- Don't describe how a call sounded; you only have the script's output.
- Don't change more than one setting between two measurements.
