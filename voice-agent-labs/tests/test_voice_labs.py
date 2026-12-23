"""Checks that need no Azure: settings, saved agents, and how the test caller times a call."""

import asyncio
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest import mock

from azure.ai.projects.models import (
    AgentDefinition,
    HostedAgentDefinition,
    PromptAgentDefinition,
    ProtocolVersionRecord,
    WebSearchTool,
)
from azure.core.exceptions import ResourceNotFoundError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import call_agent
import deploy_model
import voice_lab

LAB = Path(__file__).resolve().parents[1]
NATIVE = "01-native-speech"
PROMPT = "02-cascading/01-prompt-agent"
HOSTED = "02-cascading/02-hosted-agent"
LIVE = "03-gpt-live"


def load(script: str) -> ModuleType:
    """Import a script from a folder whose name Python can't import."""
    spec = importlib.util.spec_from_file_location(Path(script).stem, LAB / script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SettingsTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.env_file = Path(folder.name) / ".env"
        self.azd = {}
        for patch in (
            mock.patch.object(voice_lab, "ENV_FILE", self.env_file),
            mock.patch.object(voice_lab, "azd_value", lambda name, *_: self.azd.get(name, "")),
            mock.patch.dict(os.environ),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop("LAB_ID", None)

    def test_a_new_lab_id_is_kept_for_the_next_script(self) -> None:
        self.assertEqual(voice_lab.lab_id(), voice_lab.lab_id())

    def test_the_hosted_track_lab_id_is_reused(self) -> None:
        self.azd["LAB_ID"] = "4242"
        self.assertEqual(voice_lab.agent_name("native"), "voice-native-4242")

    def test_a_lab_id_that_azure_would_reject_stops_early(self) -> None:
        for value in ("Ada", "a--b", "-a", "a_b", "a" * 21):
            with (
                self.subTest(value),
                mock.patch.dict(os.environ, LAB_ID=value),
                self.assertRaises(SystemExit),
            ):
                voice_lab.lab_id()


class AzdTests(unittest.TestCase):
    def test_an_azd_error_message_is_not_a_value(self) -> None:
        failed = subprocess.CompletedProcess([], 1, stdout="ERROR: key not found", stderr="")
        with mock.patch.object(subprocess, "run", return_value=failed):
            self.assertEqual(voice_lab.azd_value.__wrapped__("MISSING"), "")


class DeploymentPlanTests(unittest.TestCase):
    MODELS = [
        {
            "name": "gpt-realtime-2.1",
            "version": "1",
            "isDefaultVersion": True,
            "skus": [
                {"name": "GlobalStandard", "usageName": "global"},
                {"name": "DataZoneStandard", "usageName": "zone"},
            ],
        }
    ]

    def plan(self, global_left: int, zone_left: int) -> tuple[str, int]:
        usage = [
            {"name": {"value": name}, "limit": 10, "currentValue": 10 - left}
            for name, left in (("global", global_left), ("zone", zone_left))
        ]
        return deploy_model.plan(self.MODELS, usage, "gpt-realtime-2.1", 5)[1:]

    def test_it_uses_whichever_type_has_quota(self) -> None:
        self.assertEqual(self.plan(10, 10), ("GlobalStandard", 5))
        self.assertEqual(self.plan(0, 10), ("DataZoneStandard", 5))
        self.assertEqual(self.plan(2, 1), ("GlobalStandard", 2))

    def test_no_quota_stops_before_deploying(self) -> None:
        with self.assertRaises(SystemExit):
            self.plan(0, 0)


class SavedAgentTests(unittest.TestCase):
    """Run the scripts one after another on the same saved agent, as a learner does."""

    def setUp(self) -> None:
        self.saved = {}
        self.last = None
        settings = {
            "LAB_ID": "4242",
            "REALTIME_DEPLOYMENT": "my-realtime",
            "GPT_LIVE_DEPLOYMENT": "my-live",
            "ORDERS_CONNECTION": "orders-mcp-4242",
            "SHOPPING_TOOLBOX_NAME": "store-toolbox",
        }
        connections = SimpleNamespace(
            get=lambda name: SimpleNamespace(name=name, target=f"https://{name}.example/mcp")
        )
        toolboxes = SimpleNamespace(
            get=lambda name: SimpleNamespace(name=name, default_version="3")
        )
        project = SimpleNamespace(connections=connections, toolboxes=toolboxes)
        for patch in (
            mock.patch.dict(os.environ, settings),
            mock.patch.object(voice_lab, "azd_value", lambda name, *_: settings.get(name, "")),
            mock.patch.object(voice_lab, "project", lambda: nullcontext(project)),
            mock.patch.object(voice_lab, "latest", lambda _, name: self.saved[name]),
            mock.patch.object(voice_lab, "save", self.save),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def save(self, _, name: str, definition: AgentDefinition) -> str:
        # Send it through JSON, so the next script gets only what Foundry would store.
        self.last = type(definition)(json.loads(json.dumps(definition.as_dict())))
        self.saved[name] = self.last
        return "7"

    def run_script(self, script: str, *arguments: str) -> dict:
        with mock.patch.object(sys, "argv", [script, *arguments]):
            load(script).main()
        return self.last.as_dict()

    def test_later_parts_keep_what_you_changed_before(self) -> None:
        self.run_script(f"{NATIVE}/01-first-call/create_agent.py")
        self.run_script("set_pause.py", "native", "900")
        for script in ("02-connect-the-store/connect_tools", "03-orders-specialist/add_specialist"):
            agent = self.run_script(f"{NATIVE}/{script}.py")
            self.assertEqual(agent["model"], "my-realtime")
            self.assertEqual(agent["audio"]["input"]["turn_detection"]["silence_duration_ms"], 900)

    def test_the_specialist_split_gives_each_tool_one_owner(self) -> None:
        self.run_script(f"{NATIVE}/01-first-call/create_agent.py")
        connected = self.run_script(f"{NATIVE}/02-connect-the-store/connect_tools.py")
        split = self.run_script(f"{NATIVE}/03-orders-specialist/add_specialist.py")
        self.assertNotIn("tools", split)
        front_desk, orders = split["subagent_config"]["subagents"]
        self.assertEqual(front_desk["tools"], connected["tools"])
        self.assertEqual(labels(orders), ["orders"])
        self.assertEqual(front_desk["handoff_conditions"][0]["target"], orders["id"])
        self.assertEqual(orders["handoff_conditions"][0]["target"], front_desk["id"])

        # Going back to Part 2 leaves one agent that has the store tools again.
        again = self.run_script(f"{NATIVE}/02-connect-the-store/connect_tools.py")
        self.assertEqual(again, connected)

    def test_the_voice_copy_starts_with_the_prompt_agents_own_settings(self) -> None:
        chat = PromptAgentDefinition(
            model="chat-model",
            instructions="Write a list.",
            rai_config={"rai_policy_name": "strict"},
        )
        self.saved["shopping"] = chat
        copy = self.run_script(f"{PROMPT}/create_agent.py", "shopping")
        for name in ("model", "instructions", "rai_config"):
            self.assertEqual(copy[name], chat[name])
        self.assertIs(self.saved["shopping"], chat)

    def test_only_a_prompt_agent_can_be_copied(self) -> None:
        self.saved["shopping"] = HostedAgentDefinition(cpu="1", memory="2Gi")
        with self.assertRaises(SystemExit):
            self.run_script(f"{PROMPT}/create_agent.py", "shopping")

    def test_going_back_to_the_spoken_prompt_undoes_the_toolbox(self) -> None:
        self.saved["shopping"] = PromptAgentDefinition(model="chat-model", instructions="Hi")
        self.run_script(f"{PROMPT}/create_agent.py", "shopping")
        spoken = self.run_script(f"{PROMPT}/use_spoken_prompt.py")
        connected = self.run_script(f"{PROMPT}/connect_toolbox.py")
        self.assertEqual(connected["tools"][0]["toolbox_version"], "3")
        self.assertEqual(self.run_script(f"{PROMPT}/use_spoken_prompt.py"), spoken)

    def test_a_hosted_agent_has_to_take_calls_and_then_writes_every_answer(self) -> None:
        protocols = [ProtocolVersionRecord(protocol="responses", version="2.0.0")]
        self.saved["shopping-assistant-4242"] = HostedAgentDefinition(
            cpu="1", memory="2Gi", protocol_versions=protocols
        )
        with self.assertRaises(SystemExit):
            self.run_script(f"{HOSTED}/create_agent.py")

        protocols.append(
            ProtocolVersionRecord(protocol="voice_conversation_engine", version="1.0.0")
        )
        self.saved["shopping-assistant-4242"].protocol_versions = protocols
        voice = self.run_script(f"{HOSTED}/create_agent.py")
        self.assertEqual(voice["conversation_engine"]["name"], "shopping-assistant-4242")
        # Foundry rejects a voice agent that has both a hosted agent and any of these.
        self.assertFalse({"model", "model_type", "instructions", "tools"} & set(voice))

    def test_gpt_live_asks_a_copy_that_never_needs_approval(self) -> None:
        chat = PromptAgentDefinition(model="chat-model", tools=[WebSearchTool()])
        self.saved["shopping"] = chat
        voice = self.run_script(f"{LIVE}/01-prompt-agent/create_agent.py", "shopping")
        self.assertEqual(
            voice["delegation"],
            {
                "type": "foundry_managed_agent",
                "agent_name": "shopping-prompt-voice-4242",
                "agent_version": "7",
            },
        )
        copy = self.saved["shopping-prompt-voice-4242"]
        self.assertEqual(copy.model, "chat-model")
        # Nobody on a call can approve a tool, so Foundry refuses to wait for that.
        self.assertEqual({tool["require_approval"] for tool in copy.tools}, {"never"})
        self.assertIs(self.saved["shopping"], chat)

    def test_nothing_is_saved_before_gpt_live_is_deployed(self) -> None:
        self.saved["shopping"] = PromptAgentDefinition(model="chat-model")
        del os.environ["GPT_LIVE_DEPLOYMENT"]
        with (
            mock.patch.object(voice_lab, "azd_value", lambda *_: ""),
            mock.patch.object(voice_lab, "ENV_FILE", LAB / "no-such-file"),
            self.assertRaises(SystemExit),
        ):
            self.run_script(f"{LIVE}/01-prompt-agent/create_agent.py", "shopping")
        self.assertEqual(list(self.saved), ["shopping"])


def labels(agent: dict) -> list[str]:
    return [tool["server_label"] for tool in agent["tools"] if tool["type"] == "mcp"]


def sound(reply: str, seconds: float) -> dict:
    size = round(seconds * call_agent.RATE * 2 * 4 / 3)  # Base64 text for that much audio
    return {
        "type": "response.output_audio.delta",
        "response_id": reply,
        "item_id": f"speech in {reply}",
        "delta": "A" * size,
    }


def started(reply: str) -> dict:
    return {"type": "response.created", "response": {"id": reply}}


def done(*output: dict) -> dict:
    return {"type": "response.done", "response": {"status": "completed", "output": list(output)}}


class CleanUpTests(unittest.TestCase):
    """Two learners share a project. Clean up after the one whose LAB_ID is 4242."""

    PROJECT = (
        "/subscriptions/s/resourceGroups/g/providers/Microsoft.CognitiveServices"
        "/accounts/a/projects/p"
    )
    AGENTS = (
        "voice-native-4242", "voice-live-prompt-4242", "shopping-prompt-voice-4242",
        "voice-native-9999", "shopping-assistant-4242",
    )

    def setUp(self) -> None:
        self.deleted = []
        connections = [SimpleNamespace(name=f"orders-mcp-{lab_id}") for lab_id in (4242, 9999)]
        project = SimpleNamespace(
            agents=SimpleNamespace(get=self.get_agent, delete=self.deleted.append),
            connections=SimpleNamespace(list=lambda: connections),
        )
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for patch in (
            mock.patch.dict(os.environ, LAB_ID="4242", AZURE_AI_PROJECT_ID=self.PROJECT),
            mock.patch.object(voice_lab, "ENV_FILE", Path(folder.name) / ".env"),
            mock.patch.object(voice_lab, "project", lambda: nullcontext(project)),
            mock.patch.object(voice_lab, "az", self.az),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def get_agent(self, name: str) -> None:
        if name not in self.AGENTS:
            raise ResourceNotFoundError(name)

    def az(self, *command: str) -> list | None:
        if "list" not in command:
            self.deleted.append(" ".join(command))
            return None
        if command[0] == "acr":
            return ["orders-mcp-4242", "orders-mcp-9999"]
        return [{"name": "mcp-orders-4242"}, {"name": "mcp-orders-9999"}]

    def clean_up(self, answer: str) -> None:
        with mock.patch("builtins.input", return_value=answer), mock.patch("builtins.print"):
            load("04-clean-up/delete_voice_labs.py").main()

    def test_it_deletes_only_your_things_and_voice_agents_first(self) -> None:
        voice_lab.save_setting("ORDERS_REGISTRY", "registry")
        self.clean_up("DELETE")
        self.assertEqual(self.deleted[:3], list(self.AGENTS[:3]))
        connection, app, image = self.deleted[3:]
        self.assertIn("--connection-name orders-mcp-4242", connection)
        self.assertIn("--name mcp-orders-4242", app)
        self.assertIn("--repository orders-mcp-4242", image)

    def test_any_other_answer_deletes_nothing(self) -> None:
        self.clean_up("yes")
        self.assertEqual(self.deleted, [])

    def test_without_your_own_orders_server_it_never_asks_azure(self) -> None:
        with mock.patch.object(voice_lab, "az", side_effect=SystemExit("AuthorizationFailed")):
            self.clean_up("DELETE")
        self.assertEqual(self.deleted, list(self.AGENTS[:3]))


class CallTests(unittest.TestCase):
    """Replay events with a pretend clock."""

    TOOL = {"id": "t1", "type": "mcp_call", "name": "get_stock", "arguments": "{}"}
    TOOL_STARTS = {"type": "response.output_item.added", "item": TOOL}
    TOOL_ENDS = {"type": "response.output_item.done", "item": TOOL}

    def setUp(self) -> None:
        self.call = call_agent.Call(connection=None)
        self.call.turn = call_agent.Turn(asked=10.0)

    def replay(self, *events: tuple[float, dict]) -> None:
        for now, event in events:
            self.call.handle(event, now)

    def test_a_tool_result_is_not_the_answer(self) -> None:
        self.replay(
            (10.5, started("r1")),
            (10.8, sound("r1", 2.0)),  # "Let me check."
            (11.0, self.TOOL_STARTS),
            (11.1, done(self.TOOL)),
            (11.4, self.TOOL_ENDS),
        )
        self.assertTrue(self.call.running)
        self.assertIsNone(self.call.turn.answer)

        # The answer arrives while "Let me check" is still playing, so it's heard after that.
        self.replay((11.5, started("r2")), (12.0, sound("r2", 1.0)), (12.2, done()))
        self.assertFalse(self.call.running)
        self.assertAlmostEqual(self.call.turn.first, 10.8)
        self.assertAlmostEqual(self.call.turn.answer, 12.8)
        self.assertAlmostEqual(self.call.turn.talked, 3.0, places=3)

    def test_a_filler_that_outlasts_the_tool_is_not_the_answer(self) -> None:
        self.replay(
            (10.5, started("r1")),
            (10.8, sound("r1", 0.4)),
            (10.9, self.TOOL_STARTS),
            (11.0, self.TOOL_ENDS),
            (11.1, sound("r1", 0.4)),  # The rest of "Let me check."
            (11.2, done(self.TOOL)),
        )
        self.assertIsNone(self.call.turn.answer)

        self.replay((11.5, started("r2")), (12.0, sound("r2", 1.0)), (12.2, done()))
        self.assertAlmostEqual(self.call.turn.first, 10.8)
        self.assertAlmostEqual(self.call.turn.answer, 12.0)

    def test_a_filler_that_starts_after_the_tool_is_not_the_answer(self) -> None:
        self.replay(
            (10.5, started("r1")),
            (10.6, self.TOOL_STARTS),
            (10.7, self.TOOL_ENDS),
            (10.8, sound("r1", 0.4)),  # "Let me check," too late for such a quick tool
            (10.9, done(self.TOOL)),
            (11.5, started("r2")),
            (12.0, sound("r2", 1.0)),
            (12.2, done()),
        )
        self.assertAlmostEqual(self.call.turn.first, 10.8)
        self.assertAlmostEqual(self.call.turn.answer, 12.0)

    def test_a_reply_that_fails_is_not_an_answer(self) -> None:
        self.replay(
            (10.5, started("r1")),
            (10.8, sound("r1", 1.0)),
            (11.0, {"type": "response.done", "response": {"status": "failed"}}),
        )
        self.assertIsNone(self.call.turn.answer)
        self.assertTrue(self.call.turn.failed)

    def test_a_tool_that_never_finishes_leaves_the_question_open(self) -> None:
        events = (
            (10.5, started("r1")),
            (10.8, sound("r1", 1.0)),
            (11.0, self.TOOL_STARTS),
            (11.1, done(self.TOOL)),
        )
        self.replay(*events)
        turn = asyncio.run(self.call.finish_turn(limit=0.1))
        self.assertIsNone(turn.answer)

        # If you interrupt on purpose, the first sound is all that the call waits for.
        self.setUp()
        self.replay(*events)
        turn = asyncio.run(self.call.finish_turn(limit=0.1, interrupt=True))
        self.assertAlmostEqual(turn.answer, 10.8)

    def test_a_reply_that_was_interrupted_does_not_answer_the_next_question(self) -> None:
        self.replay((10.5, started("r1")), (10.8, sound("r1", 5.0)))
        self.call.ask(b"")
        self.call.turn.asked = 12.0
        self.replay((12.1, sound("r1", 1.0)))
        self.assertIsNone(self.call.turn.first)

    def test_a_reply_during_a_pause_is_reported_and_not_timed(self) -> None:
        self.call.ask(b"")  # The caller hasn't finished yet.
        self.replay((10.9, {"type": "input_audio_buffer.speech_stopped"}))
        self.assertTrue(self.call.turn.noticed_early)  # Even if no sound comes in time
        self.replay((11.0, started("r1")), (11.2, sound("r1", 1.0)))
        self.assertIsNone(self.call.turn.first)

    def test_a_handoff_that_fails_ends_the_turn_without_an_answer(self) -> None:
        handoff = {"id": "h1", "type": "function_call", "name": "handoff"}
        self.replay(
            (10.5, started("r1")),
            (10.6, sound("r1", 1.0)),
            (10.7, done(handoff)),
            (10.8, {"type": "session.handoff.started"}),
            (10.9, {"type": "session.handoff.aborted", "reason": "error"}),
        )
        self.assertFalse(self.call.running)
        self.assertTrue(self.call.turn.failed)
        self.assertIsNone(self.call.turn.answer)

    HANG_UP = {"type": "system_tool", "name": "end_conversation"}

    def test_a_silent_hang_up_replies_to_the_goodbye_without_a_time(self) -> None:
        self.replay(
            (10.5, started("r1")),
            (10.6, {"type": "response.output_item.done", "item": self.HANG_UP}),
            (10.7, done(self.HANG_UP)),
        )
        self.assertTrue(self.call.running)  # Not over until the service hangs up
        self.replay((13.0, {"type": "session.end_conversation.completed"}))
        self.assertFalse(self.call.running)
        self.assertTrue(self.call.turn.replied)
        self.assertIsNone(self.call.turn.answer)

    def test_a_goodbye_waits_for_the_hang_up_but_still_counts_if_the_line_drops(self) -> None:
        self.replay(
            (10.5, started("r1")),
            (10.8, sound("r1", 2.0)),
            (11.0, {"type": "response.output_item.done", "item": self.HANG_UP}),
            (11.1, done(self.HANG_UP)),
        )
        self.call.ended = True
        turn = asyncio.run(self.call.finish_turn(limit=0.1))
        self.assertAlmostEqual(turn.answer, 10.8)
        self.assertFalse(turn.hung_up)


if __name__ == "__main__":
    unittest.main()
