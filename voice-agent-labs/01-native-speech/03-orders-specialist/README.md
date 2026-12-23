# Lab 01.3 - Add an orders specialist

**Prerequisite:** [Lab 01.2 - Connect the store's tools](../02-connect-the-store/).

**About 35 minutes** · **Deploys an MCP server** · **Uses inline agents (preview)**

"I ordered a backpack. Can I still send it back?" That's about one customer's order.
The inventory doesn't know about orders, and the policies only have general rules. In
Part 2, you connected two servers that setup had already created. Your project has nothing
like that for orders yet, so this time you add the server yourself.

In this part, you read, run, and deploy a small MCP server that looks up orders, and
connect it to your project. Then you give it to an **inline agent**: a specialist inside
the same voice agent that only handles orders.

## 1. Ask about an order

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/call_agent.py native "What was in order one zero zero one?"
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/call_agent.py native "What was in order one zero zero one?"
    ```

**Check:** The agent says that it can't look up orders, and there's no `Tool:` line.

## 2. Read the server

An MCP server can be one short file. [`server.py`](orders-mcp/server.py) turns a Python
function into a tool:

```python
@mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
def lookup_order(order_number: str) -> dict[str, object]:
    """Look up an order: the item, price paid, delivery, and days left to return it.

    Send the number in digits, such as 1001.
    """
    # The model may still send "ORD-1001" or "order 1001", so only the digits count.
    order_id = "ORD-" + re.sub(r"\D", "", order_number)
    order = ORDERS.get(order_id)
    if order is None:
        return {
            "status": "not_found",
            "message": "No order has this number. Ask the caller to repeat it slowly.",
        }
    days_left = RETURN_WINDOW_DAYS - order["delivered_days_ago"]
    ...
```

The text under the function name tells the model what the tool is for and how to write the
number. The type of `order_number` becomes the tool's input. The three orders in the file
are made up, and they're the same ones that the hosted agent labs use.

This tool was written for a phone call:

| Choice | Why it helps on a call |
| --- | --- |
| One call answers the whole question | In Part 2, the caller waited for three calls in a row. |
| It asks for digits, and ignores everything else | A caller may say "O R D one zero zero one" or just "one zero zero one". Both find the order. |
| It returns the days that are left | The model doesn't have to calculate anything, which is slow and easy to get wrong. |
| It returns only what the agent needs | The model reads every result again on each later turn. |
| Its error says what to do next | The agent can ask for the number again instead of apologizing. |

## 3. Run it on your computer

Use two terminals from the repository root.

=== "macOS / Linux (bash)"

    Terminal 1:

    ```bash
    uv run python voice-agent-labs/01-native-speech/03-orders-specialist/orders-mcp/server.py
    ```

    Terminal 2:

    ```bash
    uv run python voice-agent-labs/01-native-speech/explore_mcp.py http://127.0.0.1:8080/mcp \
      --tool lookup_order order_number="O R D 1 0 0 1"
    ```

=== "Windows (PowerShell)"

    Terminal 1:

    ```powershell
    uv run python voice-agent-labs/01-native-speech/03-orders-specialist/orders-mcp/server.py
    ```

    Terminal 2:

    ```powershell
    uv run python voice-agent-labs/01-native-speech/explore_mcp.py http://127.0.0.1:8080/mcp `
      --tool lookup_order order_number="O R D 1 0 0 1"
    ```

**Check:** The order is found. It's a Trail Daypack, and `return_days_left` is `23`. Then
try `order_number=9999` and read what the agent would be told.

Stop the server with Ctrl+C. It didn't ask for a sign-in because it only listens on your
own computer. For the same reason, Foundry can't reach it. Next, you put it in Azure,
where it does need one.

## 4. Deploy it and connect it to your project

[`deploy.py`](deploy.py) does four things:

1. **Builds a container image** in the registry that setup created. The build runs in
   Azure, so you don't need Docker.
2. **Starts the server** as a container app named `mcp-orders-<LAB_ID>`, next to the
   inventory server. The internet can't reach it yet.
3. **Requires a sign-in, and then opens the server.** It uses the same rules as the
   inventory server. Azure rejects a request that has no valid Microsoft Entra token, and
   the server then checks for the `Inventory.Read` role. Your project's identity already
   has that role.
4. **Creates a project connection** named `orders-mcp-<LAB_ID>`.

The connection is what your agent needs. It has a name and five settings, which you can
find at the end of [`orders.bicep`](orders.bicep):

```bicep
name: 'orders-mcp-${labId}'
properties: {
  category: 'RemoteTool'
  target: 'https://${orders.properties.configuration.ingress.fqdn}/mcp'
  authType: 'ProjectManagedIdentity'
  audience: audience
  isSharedToAll: true
}
```

`target` is the server's address. `authType` tells Foundry to sign in as your project, and
`audience` names the app that the token is for. `isSharedToAll` lets everyone in the
project use the connection. The two connections in Part 2 work the same way. Setup created
them for you.

**Before you run it:** This creates resources in the workshop's resource group, and it
needs Contributor there. The app stops when nobody calls it, so it costs very little.
[Lab 04](../../04-clean-up/) deletes it.

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/01-native-speech/03-orders-specialist/deploy.py
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/01-native-speech/03-orders-specialist/deploy.py
    ```

**Check:** The last line is `Connection: orders-mcp-123456`, with your own `LAB_ID`.

<details>
<summary>If you share a project and can't deploy</summary>

Ask your instructor to run `deploy.py` once and tell you the connection name that it
prints. Save that name in place of `orders-mcp-123456`, and continue with the rest of the
lab:

=== "macOS / Linux (bash)"

    ```bash
    echo 'ORDERS_CONNECTION=orders-mcp-123456' >> voice-agent-labs/.env
    ```

=== "Windows (PowerShell)"

    ```powershell
    Add-Content voice-agent-labs/.env 'ORDERS_CONNECTION=orders-mcp-123456'
    ```

</details>

Now call the server in Azure, first as a stranger and then as yourself:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/01-native-speech/explore_mcp.py orders --no-token
    uv run python voice-agent-labs/01-native-speech/explore_mcp.py orders \
      --tool lookup_order order_number=1001
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/01-native-speech/explore_mcp.py orders --no-token
    uv run python voice-agent-labs/01-native-speech/explore_mcp.py orders `
      --tool lookup_order order_number=1001
    ```

**Check:** The first call returns `401 Unauthorized`, and the second one returns the order.

The first call can take several seconds, because Azure has to start the server. On a real
phone line, a caller would wait for that. For production, keep one copy running by setting
`minReplicas` to 1.

## 5. Give it to an inline agent

You could add this tool to the ones that the agent already has. Instead, split the agent in
two. The **front desk** answers the call and handles products, stock, and return rules.
**Orders** takes over when the caller asks about an order.

Both are inline agents: instructions and tools that live inside your voice agent. They
aren't separate agents in Foundry. Only one is active at a time, and both use the same
voice model, so there's no second model to wait for.
[`add_specialist.py`](add_specialist.py) defines them:

```python
front_desk = InlineVoiceSubagent(
    id="$entrypoint",
    instructions=read("front-desk.txt"),
    tools=[*store_tools, hang_up],
    handoff_conditions=[
        VoiceAgentHandoffCondition(
            id="to_orders",
            target="orders",
            condition="The caller asks about an order that they already placed.",
        )
    ],
    ...
)
orders = InlineVoiceSubagent(
    id="orders",
    instructions=read("orders.txt"),
    tools=[orders_tool, hang_up],
    handoff_conditions=[...],  # Back to the front desk
    ...
)
```

- **`$entrypoint`** is the name of the inline agent that answers every call.
- **`instructions`** describe one job each: [`front-desk.txt`](front-desk.txt) and
  [`orders.txt`](orders.txt). Both agents also follow [`shared.txt`](shared.txt), which has
  the personality, tone, and limits. It tells them never to mention a transfer, because the
  caller talks to one assistant.
- **`tools`** belong to one agent. The front desk can't call `lookup_order`, and orders
  can't search the inventory.
- **`condition`** is a sentence that the model reads to decide when to hand off. It's
  guidance, not access control.

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/01-native-speech/03-orders-specialist/add_specialist.py
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/01-native-speech/03-orders-specialist/add_specialist.py
    ```

**Check:** The script prints `Saved voice-native-123456` with a new version number.

## 6. Look up an order

**Before you run it:** The caller asks three questions. Which ones need a handoff?

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/call_agent.py native \
      "What was in order one zero zero one, and can I still return it?" \
      "And order one zero zero two?" \
      "Do you have the Archive Cotton Crew Tee in ink, size medium?"
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/call_agent.py native `
      "What was in order one zero zero one, and can I still return it?" `
      "And order one zero zero two?" `
      "Do you have the Archive Cotton Crew Tee in ink, size medium?"
    ```

A handoff has a line of its own. The numbers here only show the format:

```text
Handoff: to orders (0.4 s)
Tool:    lookup_order {"order_number":"1001"} (0.2 s)
```

**Check:**

- The first question goes to `orders`. It's the Trail Daypack, and there are twenty-three
  days left to return it.
- The second one stays there. The hiking boots arrived 45 days ago, so they can't go back.
- The third one returns to `$entrypoint`, which is the front desk.

If the first question gets no `Tool:` line, the server was probably still starting. Make
the call again.

Compare the `Waited:` lines of the first two. Both make one tool call, but only the first
one pays for a handoff.

Now call the agent in the playground and read out an order number slowly. If the agent
starts to answer between two digits, give callers more time with
`voice-agent-labs/set_pause.py native 800`, as you did in Part 1.

## When to use an inline agent

One agent could have handled this many tools. You split it here to see how a handoff works
while there's still little to follow. In your own voice agent, split when:

- the instructions cover jobs that have little in common, and the model starts to mix them
  up
- one job uses tools that the others shouldn't be able to call

Keep one agent when callers move back and forth between topics, because every handoff takes
time. After a handoff, the model also has new instructions to read, so its first reply can
start later.

Orders need one more thing before real customers call. Your agent reads out an order to
anyone who knows its number, and a real one would check who's calling first. For longer
numbers, the
[digit recognition sample](https://github.com/microsoft/voice-agent/tree/main/samples/digit_recognition)
shows how to double-check what the model heard.

## What you learned

An MCP server is a small program with a description that a model can read. The project
connection turns it into something your agent can use, without a key. The best tools for a
call answer in one step, accept what people actually say, and do the thinking for the
model.

## References

- [Use inline subagents in a voice agent](https://learn.microsoft.com/azure/foundry/agents/how-to/use-inline-subagent-voice-agent)
- [Subagents for voice agents](https://learn.microsoft.com/azure/foundry/agents/concepts/voice-agent-subagents)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [Handoff sample](https://github.com/microsoft/voice-agent/tree/main/samples/handoff_example)

You've finished Option 1. To compare it with the others,
[choose another option](../../).

[Next: Lab 04 - Clean up](../../04-clean-up/)

<details>
<summary>Optional: Do this lab with a coding agent</summary>

> Use the run-lab skill to guide me through `voice-agent-labs/01-native-speech/03-orders-specialist`.
> Ask for my permission before you deploy the server, and ask which questions I expect to
> cause a handoff.

</details>
