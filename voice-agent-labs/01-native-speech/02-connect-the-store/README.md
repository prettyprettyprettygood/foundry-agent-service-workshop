# Lab 01.2 - Connect the store's tools

**Prerequisite:** [Lab 01.1 - Make your first call](../01-first-call/).

**About 20 minutes** · **Saves a new agent version**

"Do you have it in ink, size medium?" Your voice agent answers quickly and politely that
it doesn't know. The store does know: setup already deployed an MCP server that reads its
inventory, and a knowledge base with its return policies.

In this part, you connect both to your voice agent, which calls them itself in the middle
of the conversation. Then you find out what that costs, because the caller waits for every
lookup.

## 1. Explore the inventory server

**MCP (Model Context Protocol)** is a standard way for a server to describe its tools and
for an agent to call them. The [prompt agent track](../../../prompt-agent-labs/02-tools-and-skills/03-mcp/)
connects this same server to a text agent. For a voice agent, look at it with one more
question in mind: how many calls does it take to answer a customer?

First, check that the server responds:

=== "macOS / Linux (bash)"

    ```bash
    inventory_url=$(azd env get-value INVENTORY_MCP_URL --cwd setup-foundry) &&
      test -n "$inventory_url" &&
      curl --fail --silent --show-error "${inventory_url%/}/health"
    ```

=== "Windows (PowerShell)"

    ```powershell
    $inventoryUrl = azd env get-value INVENTORY_MCP_URL --cwd setup-foundry
    if ($LASTEXITCODE -ne 0 -or -not $inventoryUrl) { throw 'INVENTORY_MCP_URL is missing.' }
    Invoke-RestMethod "$($inventoryUrl.TrimEnd('/'))/health"
    ```

Then list its tools. [`explore_mcp.py`](../explore_mcp.py) reads the server's address from
your project and signs in as you:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/01-native-speech/explore_mcp.py inventory
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/01-native-speech/explore_mcp.py inventory
    ```

Your agent gets the same list: a name, one sentence about what each tool does, and its
inputs.

**Before you continue:** A caller says, "the crew tee in ink, size medium." `get_stock`
needs an exact SKU. Which calls get you from one to the other?

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/01-native-speech/explore_mcp.py inventory \
      --tool search_products query="crew tee"
    uv run python voice-agent-labs/01-native-speech/explore_mcp.py inventory \
      --tool get_product product_id=SA-PROD-0001
    uv run python voice-agent-labs/01-native-speech/explore_mcp.py inventory \
      --tool get_stock sku=SA-0001-INK-M
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/01-native-speech/explore_mcp.py inventory `
      --tool search_products query="crew tee"
    uv run python voice-agent-labs/01-native-speech/explore_mcp.py inventory `
      --tool get_product product_id=SA-PROD-0001
    uv run python voice-agent-labs/01-native-speech/explore_mcp.py inventory `
      --tool get_stock sku=SA-0001-INK-M
    ```

**Check:** The last call returns five locations, with 33 units in the Online Warehouse and
11 in the New York store. It took three calls, and each one needed the result of the one
before.

## 2. Connect the server and the policies

[`connect_tools.py`](connect_tools.py) loads your agent, changes its tools, instructions,
and greeting, and saves the result as a new version. These are its tools now:

```python
definition.tools = [
    voice_lab.mcp_tool(project, "inventory", "inventory-mcp"),
    voice_lab.mcp_tool(project, "refund_policies", "refund-policies-kb"),
    VoiceAgentEndConversationSystemTool(),
]
```

`mcp_tool`, in [`voice_lab.py`](../../voice_lab.py), turns a project connection into a
tool. For a voice agent, it comes down to this:

```python
connection = client.connections.get(connection_name)
return VoiceAgentMcpTool(
    server_label=label,
    server_url=connection.target,
    project_connection_id=connection.name,
    require_approval="never",
)
```

- **The address** comes from the connection, so there's no URL to copy.
- **The sign-in** comes from the connection too. Both connections use your project's
  managed identity, which setup allowed to use these servers. The agent holds no key.
- **Approval** is off, because a caller has nothing to click. That's fine here, since both
  servers can only read. For a tool that changes something, have the agent confirm aloud
  first, and let the tool check the request too.

The return policies are a Foundry IQ knowledge base. A knowledge base has an MCP endpoint,
so it connects in the same way as the inventory.

You could also add a server in the portal, where **Add a MCP tool** asks for a name, an
endpoint, and how to sign in. This lab uses a script because setup already created the
connections.

Now compare the new instructions with the ones from Part 1. Press Q to close the
comparison if it fills the screen:

=== "macOS / Linux (bash)"

    ```bash
    git diff --no-index voice-agent-labs/01-native-speech/01-first-call/instructions.txt \
      voice-agent-labs/01-native-speech/02-connect-the-store/instructions.txt
    ```

=== "Windows (PowerShell)"

    ```powershell
    git diff --no-index voice-agent-labs/01-native-speech/01-first-call/instructions.txt `
      voice-agent-labs/01-native-speech/02-connect-the-store/instructions.txt
    ```

Three of the new rules exist because this is a call:

- **Say a few words before the first lookup, and only once**, so the line doesn't go
  quiet. Words before every lookup would make the caller wait for each sentence.
- **Give the counts at the two places that have the most, then offer the rest.** Five
  stores in a row are too many to remember.
- **Turn cents into dollars.** The tool returns `3800`, and nobody wants to hear that.

Save the new version:

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/01-native-speech/02-connect-the-store/connect_tools.py
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/01-native-speech/02-connect-the-store/connect_tools.py
    ```

**Check:** The script prints `Saved voice-native-123456` with your own `LAB_ID` and a higher
version number than before.

## 3. Ask about stock and returns

**Before you ask:** Which question needs the most tool calls? Which one can't the agent
answer?

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/call_agent.py native \
      "Do you have the Archive Cotton Crew Tee in ink, size medium? How much is it?" \
      "I bought an unused scarf with tags at a Street Archive outlet on November tenth, twenty twenty-six. Today is December first, twenty twenty-six. What's my last day to return it?" \
      "Does Florida law give me extra rights to return an online order?"
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/call_agent.py native `
      "Do you have the Archive Cotton Crew Tee in ink, size medium? How much is it?" `
      "I bought an unused scarf with tags at a Street Archive outlet on November tenth, twenty twenty-six. Today is December first, twenty twenty-six. What's my last day to return it?" `
      "Does Florida law give me extra rights to return an online order?"
    ```

Each tool call has a line of its own, with its inputs and how long it took. The numbers
here only show the format. Yours will differ:

```text
Tool:    search_products {"query":"Archive Cotton Crew Tee"} (0.3 s)
Tool:    get_product {"product_id":"SA-PROD-0001"} (0.3 s)
Tool:    get_stock {"sku":"SA-0001-INK-M"} (0.2 s)
Agent:   Let me check. Yes, thirty-three online and eleven in New York. It's thirty-eight dollars.
Waited:  noticed you'd finished 0.5 s, first sound 0.9 s, answer 2.6 s
```

**Check:**

- The agent finds 33 units online and 11 in New York, and says thirty-eight dollars.
- The last day to return the scarf is January 31, 2027.
- For Florida, the agent says that the policies don't give a Florida rule, and it doesn't
  make one up.
- Each answer starts with one short phrase, such as "Let me check," and nothing more
  until the answer.

Read the query in each `Tool:` line too. The model writes it, so it can change what the
caller said. In one test run, "an unused scarf" became "a used scarf".

Now call the agent in the playground and ask about the tee yourself. Talk over the answer,
then ask, "Can you put one aside for me?" It can't, and it says so.

## 4. Find out where the time went

Compare the `Waited:` line for the tee with the ones from Part 1. **First sound** and
**answer** have moved apart. The first sound is "Let me check," and the answer comes once
the tools are done.

**Before you open the trace:** Do you expect the three calls to run side by side, or one
after another?

On your agent's page, open **Traces**, select the most recent call, and find the turn about
the tee in **Trajectories**. The tool spans follow each other, because each call needs the
result of the one before. By default, the trace doesn't record what was asked. For the
inputs, use the script's `Tool:` lines.

**Check:** You can say how much of the wait was tools, and why the agent couldn't run them
at the same time.

The words before a lookup don't make the answer any faster. They tell the caller that
someone's still there. To make the answer itself faster, you need fewer calls. The
inventory server was built for any agent, and it's precise rather than quick to talk to.
In the next part, you build a server that answers a caller's question in one call.

## What you learned

A voice agent can call MCP servers by itself, through project connections that hold the
address and the sign-in. On a call, a tool isn't only right or wrong. It's also a silence,
so the number of calls between a question and its answer matters.

## References

- [Connect agents to MCP tools](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/model-context-protocol)
- [How the inventory server is protected](../../../hosted-agent-labs/03-tools-toolbox/02-mcp/#who-can-call-the-server)
- [Voice agent with MCP sample](https://github.com/microsoft/voice-agent/blob/main/samples/voice_agent_with_mcp.py)

[Next: Lab 01.3 - Add an orders specialist](../03-orders-specialist/)

<details>
<summary>Optional: Do this lab with a coding agent</summary>

> Use the run-lab skill to guide me through `voice-agent-labs/01-native-speech/02-connect-the-store`.
> Ask which tool calls I expect before each question, and pause while I read the trace.

</details>
