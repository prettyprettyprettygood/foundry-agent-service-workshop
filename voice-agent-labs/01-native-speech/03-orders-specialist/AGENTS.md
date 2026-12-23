# Lab 01.3 - Add an orders specialist: instructions for coding agents

Read the root `AGENTS.md` and this folder's `README.md`.

## Goal
- Build and deploy an MCP server that looks up orders, connect it to the project, and hand order questions to an inline agent.

## Prerequisites and state
- Lab 01.2 is complete, so `voice-native-<LAB_ID>` has the inventory and policy tools.
- `deploy.py` needs Contributor on the workshop's resource group. A learner without it uses the instructor's connection, as described in step 4 of the README.
- Inline agents are in preview. Check their use against Microsoft Learn if a call fails in an unexpected way.

## Settings
| Name | Secret? | Source |
|---|---|---|
| `LAB_ID` | No | `voice-agent-labs/.env` |
| `SERVICE_INVENTORYMCP_RESOURCE_NAME`, `INVENTORY_MCP_AUDIENCE`, `AZURE_AI_PROJECT_ID` | No | Setup azd environment |
| `ORDERS_CONNECTION` | No (connection name only) | `deploy.py`, or the instructor |
| `ORDERS_REGISTRY` | No | `deploy.py` |
| Access tokens | Yes | The scripts request them. Never print one |

## Steps
1. Ask the agent about an order, and confirm that it can't answer.
2. Read `lookup_order` together. Ask which of its choices would matter less in a chat.
3. Run the server locally in one terminal and call it from another. Stop it afterwards.
4. Say what `deploy.py` creates: an image, a container app, and a project connection. Ask before running it. Then make the unsigned and the signed-in call.
5. Walk through the two inline agents, and run `add_specialist.py`.
6. Get a prediction about the handoffs, then ask the three questions.

## Human steps
- Permission to deploy.
- Calling the agent in the portal and reading out an order number slowly.

## Verify
- The local call finds `ORD-1001` with `return_days_left` 23, and `9999` returns `not_found`.
- The unsigned call prints `401 Unauthorized`. The signed-in call returns the order.
- The first question shows `Handoff: to orders` and `lookup_order`. The second shows `lookup_order` without a handoff. The third shows `Handoff: to $entrypoint` and `get_stock`.
- The replies match the tool results, and the agent never mentions a transfer.

## Teach-back
1. What does the project connection add that the server's address alone doesn't?
2. Name two choices in `lookup_order` that make the call shorter or safer.
3. When is one agent with more tools better than two inline agents?

## Cost
- About 35 minutes. The image build takes a minute or two of registry build time. The container app scales to zero. Calls use audio tokens.

## Cleanup
- Follow the [cleanup lab](../../04-clean-up/). It deletes the container app, the image, and the connection that this learner deployed, and leaves an instructor's connection alone.

## Known issues
| Symptom | Fix |
|---|---|
| Port 8080 is in use | Stop the other program, or skip step 3 and test the deployed server. |
| `deploy.py` pauses at `Starting mcp-orders-` the first time | The Azure CLI is downloading Bicep. Wait. |
| An authorization error from `deploy.py` | The learner needs Contributor on the resource group. Use the instructor's connection instead. |
| The signed-in call returns `401` or `403` | Ask the organizer to check the learner's `Inventory.Read` role. |
| The first order question is slow or has no tool | The server was starting. Call it once with `explore_mcp.py`, then try again. |
| The call moves back and forth between the two agents | Read both conditions together. If they overlap, that's a finding worth discussing. |

## Don't
- Don't type permission for the learner, assign roles, or change the inventory server.
- Don't add a tool that changes orders or issues refunds.
