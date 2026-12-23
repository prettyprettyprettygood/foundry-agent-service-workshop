# Lab 01.2 - Connect the store's tools: instructions for coding agents

Read the root `AGENTS.md` and this folder's `README.md`.

## Goal
- Connect the voice agent to the inventory MCP server and the return policies, then see how much of a caller's wait is tool calls.

## Prerequisites and state
- Lab 01.1 is complete, so `voice-native-<LAB_ID>` exists.
- Setup created the connections `inventory-mcp` and `refund-policies-kb` in the same project. Both are missing if the learner opted out of the inventory apps.
- `connect_tools.py` replaces the agent's tools, instructions, and greeting, and keeps everything else, such as the pause. Running it again after Lab 01.3 takes the agent back to this part.

## Settings
| Name | Secret? | Source |
|---|---|---|
| `INVENTORY_MCP_URL` | No | Setup azd environment |
| `INVENTORY_MCP_AUDIENCE` | No | Setup azd environment; `explore_mcp.py` uses it to sign in |
| `inventory-mcp`, `refund-policies-kb` | No (connection names only) | Workshop setup |
| Access tokens | Yes | The scripts request them. Never print one |

## Steps
1. Run the health check and list the tools. Ask which calls lead from "the crew tee in ink, size medium" to a stock count, then make them.
2. Walk through `mcp_tool` and the two instruction files. Then run `connect_tools.py`.
3. Get a prediction, then ask the three questions. Match each `Tool:` line with the reply.
4. Compare **first sound** and **answer**, then pause for the trace.

## Human steps
- Calling the agent in the portal and interrupting it.
- Reading the trace in the portal.

## Verify
- `get_stock` is called with `SA-0001-INK-M`. The reply matches the result: 33 online, 11 in New York, thirty-eight dollars.
- The return deadline is January 31, 2027, and the Florida reply doesn't invent a rule.
- Each answer starts with one short phrase, such as "Let me check," and nothing more until the answer.
- `call_agent.py` ends with `RESULT: 3 of 3 questions answered`. This only means that each question got a reply, so check the content yourself.

## Teach-back
1. What does the project connection hold, and why is that better than an address and a key in the agent?
2. Why can't the agent run the three inventory calls at the same time?
3. Saying "Let me check" doesn't make the answer faster. What is it for?

## Cost
- About 20 minutes. Calls use audio tokens, and every tool result adds text tokens. The shared servers keep running.

## Cleanup
- Keep the agent for Lab 01.3. Leave the shared connections and servers alone.

## Known issues
| Symptom | Fix |
|---|---|
| `explore_mcp.py` stops with `401 Unauthorized` or `403 Forbidden` | Ask the organizer to check the learner's `Inventory.Read` role. |
| `Tools:   a server didn't answer, so its tools are missing` | Run the health check, then call again. |
| The agent answers about stock without a `Tool:` line | It guessed. Treat that as a failure, and check that the latest version has the tools. |
| `search_products` finds nothing for the tee | The query has the color or size, and every word must match. Check that the latest version has the instructions from `instructions.txt`, which search by product name only. |
| The answer about the scarf has another date | Check that the question included the purchase date, today's date, and "outlet". |

## Don't
- Don't assign roles, change shared connections, or turn on approvals.
