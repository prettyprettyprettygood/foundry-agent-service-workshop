# Lab 04 - Clean up

**Prerequisite:** You're done with the voice labs you intended to run.

**About 10 minutes** · **Deletes only your voice-lab resources**

You're done calling your voice agents, but anyone with access to the project still can. You
may also have left an orders server behind, and a voice model that holds on to some of your
quota.

One script finds what you created, shows you the list, and deletes it when you say so. The
voice models are up to you, because other people may use them.

## Before you start

- Make sure that you're done comparing. To get a deleted voice agent back, you have to
  repeat its lab.
- Do this lab before you delete your hosted agent in
  [hosted agent Lab 08](../../hosted-agent-labs/08-clean-up/). The voice agents from Labs
  02.2 and 03.2 can't answer without it.
- Your prompt agent can go before or after, in
  [prompt agent Lab 06](../../prompt-agent-labs/06-clean-up/). Your voice agents have their
  own copies of what they need from it.
- If other people use your orders server from Lab 01.3, wait until they're done. The script
  deletes it too.
- Use the copy of the repository in which you did the voice labs. Its
  `voice-agent-labs/.env` file has the `LAB_ID` that the script looks for.

## 1. Delete your voice agents and your orders server

The script only looks for these names, each followed by your `LAB_ID`:

| Name | What it is | Created in |
| --- | --- | --- |
| `voice-native` | Voice agent | Lab 01 |
| `orders-mcp` and `mcp-orders` | The orders server: its connection, its image, and the app itself | Lab 01.3 |
| `voice-prompt` | Voice agent | Lab 02.1 |
| `voice-hosted` | Voice agent | Lab 02.2 |
| `voice-live-prompt` | Voice agent | Lab 03.1 |
| `shopping-prompt-voice` | The agent that looks things up for GPT-Live | Lab 03.1 |
| `voice-live-hosted` | Voice agent | Lab 03.2 |

So in a shared project, other people's agents stay. So do the inventory server and
everything else that Setup created.

**Before you run it:** Which of these names do you expect on your list?

=== "macOS / Linux (bash)"

    ```bash
    uv run python voice-agent-labs/04-clean-up/delete_voice_labs.py
    ```

=== "Windows (PowerShell)"

    ```powershell
    uv run python voice-agent-labs/04-clean-up/delete_voice_labs.py
    ```

The script shows its list and waits. Compare it with what you expected. If it's right, type
`DELETE`. Anything else cancels, and nothing is deleted.

Now run the same command again.

**Check:** The script says `Nothing is left to delete for LAB_ID 123456.`, with your own
number. In [Foundry](https://ai.azure.com/), your prompt agent or your
`shopping-assistant` agent is still listed under **Build** > **Agents**.

## 2. Delete your voice models

Skip this step if anyone else uses the project's voice models, or if they were there before
your lab. An idle deployment costs nothing, but it reserves quota that you may need
elsewhere.

1. In Foundry, open your project, and select **Build** > **Models**.
2. Open your deployment. Its name is usually `gpt-realtime-2.1` or `gpt-live-1.2`.
3. Select the **Details** tab, then **Delete**. Read the confirmation before you agree.

**Check:** The deployment is gone from the list. Your text model is still there, because
your other agents need it.

## What cleanup leaves behind

- **Telemetry.** The traces of your calls stay in Application Insights until its retention
  period ends.
- **Questions from Lab 03, and their answers.** Your own agent answered them, so Foundry
  stores them like any other conversation with an agent. It deletes them after 60 days. The
  calls themselves weren't recorded, because the labs leave recording off.
- **Local files.** `voice-agent-labs/.env` keeps your settings, and
  `voice-agent-labs/.audio/` has the spoken test questions. Neither holds a key. You can
  delete both.

If you ran setup in an environment that only you use, and you're done with every track,
[delete the setup resources](../../hosted-agent-labs/08-clean-up/#5-delete-the-setup-resources-your-own-environment-only)
too. They keep costing money until then. Never tear down an environment that others still
use.

## References

- [Workshop setup and shared resources](../../getting-started/03-setting-up-foundry/)
- [Prompt track cleanup](../../prompt-agent-labs/06-clean-up/)
- [Hosted track cleanup](../../hosted-agent-labs/08-clean-up/)

[Back to the workshop overview](../../)

<details>
<summary>Optional: Do this lab with a coding agent</summary>

> Guide me through `voice-agent-labs/04-clean-up` using the cleanup-lab skill. Tell me what
> each name on the list is, and let me run the script and type `DELETE` myself.

</details>
