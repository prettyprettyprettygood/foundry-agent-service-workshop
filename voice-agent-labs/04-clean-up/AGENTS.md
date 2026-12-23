# Lab 04 - Clean up: instructions for coding agents

Read the root `AGENTS.md` and this folder's `README.md`. Use the cleanup-lab skill.

## Goal
- Remove what the learner created in the voice labs, without affecting shared resources or the agents from the other tracks.

## Prerequisites and state
- The learner is done with their voice agents. Find out which options they did.
- Nobody else still uses the learner's orders server. In Lab 01.3, an instructor can deploy one for a whole group.
- `voice-agent-labs/.env` still has their `LAB_ID`.

## Settings
| Name | Secret? | Source |
|---|---|---|
| `LAB_ID` | No | `voice-agent-labs/.env` |
| `ORDERS_CONNECTION`, `ORDERS_REGISTRY` | No | Lab 01.3 saves them in `voice-agent-labs/.env` |
| `FOUNDRY_PROJECT_ENDPOINT`, `AZURE_AI_PROJECT_ID` | No | Setup azd environment |

## Steps
1. Ask whether the learner also wants to delete their hosted agent. If so, this lab comes first, because the voice agents from Labs 02.2 and 03.2 need it.
2. Go through the table in the README, and ask which names the learner expects on their list.
3. Let the learner run `delete_voice_labs.py` in their own terminal. Explain what each line of the list is before they answer.
4. Run the script once more to check that nothing is left. If it finds something, it stops without an answer and deletes nothing.
5. Talk about the voice models. Delete a deployment only if the learner is sure that it's theirs and that nobody else uses it.

## Human steps
- Running the script and typing `DELETE`. Never type it for the learner, and never pipe it into the script.
- Deleting a model deployment in the portal.

## Verify
- The second run prints `Nothing is left to delete for LAB_ID`, followed by the learner's `LAB_ID`.
- The learner's own prompt agent or hosted agent is still under **Build** > **Agents**.

## Teach-back
1. Which voice agents would stop answering if the hosted agent were deleted first, and why only those?
2. Why does the script leave the voice models alone?
3. What stays behind after this lab, and for how long?

## Cost
- About 10 minutes. No new deployment or model call.

## Cleanup
- The README is the cleanup procedure. Treat setup teardown as a separate task.

## Known issues
| Symptom | Fix |
|---|---|
| `voice-agent-labs/.env has no LAB_ID` | No voice lab ran in this copy of the repository. Use the copy that the learner worked in. |
| Azure refuses to delete the container app or the image | The learner needs Contributor on the resource group, as in Lab 01.3. Run the script again after that. It finds what's left. |
| A voice agent has another number in its name | It belongs to someone else, or to another `LAB_ID`. Leave it in place. |

## Don't
- Don't delete the project, the setup connections, the inventory server, or another learner's resources. Don't run `azd down`.
- Don't delete the learner's prompt agent or hosted agent here. Their own cleanup labs do that.
