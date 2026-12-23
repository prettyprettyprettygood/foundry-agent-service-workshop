# Lab 02.1 - Give your prompt agent a voice: instructions for coding agents

Read the root `AGENTS.md` and this folder's `README.md`.

## Goal
- Create a voice agent from a prompt agent's model and instructions, hear why chat instructions don't work on a call, and fix the wording, the tools, and the silences one at a time.

## Prerequisites and state
- Prompt agent Lab 01 is complete. Ask the learner for the agent's exact name. Don't guess it from the `LAB_ID`.
- Setup created the Toolbox `shopping-assistant-toolbox` in the same project. It's missing if the learner opted out of the inventory apps.
- The voice agent is a separate agent with its own copy of the text. Nothing here changes or calls the prompt agent.
- `use_spoken_prompt.py` and `connect_toolbox.py` set the instructions, greeting, and tools of their own step, and keep other changes, such as the pause. `create_agent.py` starts over and resets those too. Running an earlier script takes the agent back to that step.

## Settings
| Name | Secret? | Source |
|---|---|---|
| Prompt agent name | No | The learner |
| `FOUNDRY_PROJECT_ENDPOINT`, `SHOPPING_TOOLBOX_NAME` | No | Setup azd environment |
| `LAB_ID` | No | Root azd environment if the learner has one; otherwise the scripts create it |

## Steps
1. Install the packages, unless another voice lab already did.
2. Explain the three stages. Ask what the model knows about how the caller sounds. Then create the agent.
3. Ask which part of the draft email will be hardest to listen to, then pause for the call. Keep the script's output for the next step.
4. Go through "What changed for speech" with `spoken.txt` open. Run `use_spoken_prompt.py`, repeat the same questions, and compare `Talked:`.
5. Compare the two spoken prompts, then run `connect_toolbox.py`. Get a prediction before the three questions.
6. Pause for the trace. Help the learner name the slowest stage before they pick a change.

## Human steps
- Calling the agent in the portal, with headphones and a microphone. You can't hear the call, so ask what the learner heard.
- Reading the trace in the portal.

## Verify
- Each script prints `Saved voice-prompt-` followed by the `LAB_ID`, with a higher version each time.
- After step 4, the agent repeats the order number, and no reply contains `To:`, `Subject:`, or `Body:`.
- After "Bye!", the script prints `Agent:   (nothing)` and then `Hung up: the agent ended the call`. A text model hangs up without a word.
- After step 5, `get_stock` is called with `SA-0001-INK-M`. The reply matches the result: 33 online, 11 in New York, thirty-eight dollars. The return deadline is January 31, 2027, and the Florida reply doesn't invent a rule.
- `RESULT: 3 of 3 questions answered` only means that each question got a reply, so check the content yourself.

## Teach-back
1. The model never hears the caller. What does it get instead, and what can go wrong there?
2. Why does the voice agent have its own copy of the instructions, and what do you have to remember because of that?
3. The filler phrases are fixed text. Why not let the model write them?
4. Which stage took the longest in your trace, and what would you change first?

## Cost
- About 30 minutes. Calls use text tokens on the existing model deployment, plus speech to text and text to speech. Nothing new is deployed.

## Cleanup
- The [cleanup lab](../../04-clean-up/) deletes the voice agent. Leave the prompt agent and the Toolbox alone.

## Known issues
| Symptom | Fix |
|---|---|
| `There's no agent named …` | Names are case-sensitive. Copy the name from **Build** > **Agents**. |
| `… isn't a prompt agent.` | It's a hosted or voice agent. Use Lab 02.2 for a hosted agent. |
| After "Bye!", the agent says goodbye and the call stays open | The agent runs an older version. Run `use_spoken_prompt.py` again, or `connect_toolbox.py` after step 5; both set the `end_conversation` description. Don't tell the model to say goodbye first: a text model then doesn't call the tool. |
| The `Tool:` lines are missing after step 5 | Check that the call used the latest version, then run `connect_toolbox.py` again. |
| Every reply starts slowly, even without tools | The model may think before it answers. A voice agent has no setting for that. Try another text model, or compare with Lab 02.2. |
| The first call to a new agent doesn't start within a minute | Run it again once. |

## Don't
- Don't edit the prompt agent, the Toolbox, or its connections.
- Don't describe how a call sounded; you only have the script's output.
