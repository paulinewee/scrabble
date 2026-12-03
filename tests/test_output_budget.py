"""Exercise the hosted entry point with local model replies and a tiny output budget."""
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
import openplay
import permissive


class OutputBudgetTest(unittest.TestCase):
    def test_cutoff_then_model_choice_then_empty_budget(self):
        client = Mock()
        calls = client.chat.completions.create
        def reply(text, finish, tokens):
            item = SimpleNamespace(message=SimpleNamespace(content=text), finish_reason=finish)
            return SimpleNamespace(choices=[item], usage=SimpleNamespace(prompt_tokens=100, completion_tokens=tokens))
        calls.side_effect = [reply("", "length", 5), reply("PICK 1", "stop", 2)]
        with (patch.dict(sys.modules, {"trajectory": SimpleNamespace(Client=lambda: client)}),
              patch.dict(os.environ, BAG_NUMBER="1"),
              patch.object(sys, "argv", ["openplay.py", "--permissive", "--random-on-output-limit"]),
              patch.object(permissive, "RETRY_LIMITS", (100_000, 7, 5))):
            openplay.main()
        self.assertEqual([call.kwargs["max_tokens"] for call in calls.call_args_list], [5, 2])
        for call, remaining, limit in zip(calls.call_args_list, [7, 2], [5, 2]):
            self.assertIn(f"{remaining} for the game, {limit} for this reply", call.kwargs["messages"][-1]["content"])
        events = [call.kwargs["payload"] for call in client.trajectories.log_event.call_args_list]
        moves = [event for event in events if "command" in event]
        self.assertEqual(moves[0]["source"], "random: reply output limit")
        self.assertEqual(moves[1]["source"], "model menu choice")
        self.assertGreater(len(moves), 2)
        for move in moves[2:]:
            self.assertEqual(move["source"], "random: game output limit")
            expected = permissive.random_option(1, move["turn"], move["menu"])
            self.assertEqual(move["command"], expected["command"])
        self.assertEqual(events[-1]["move_sources"]["model menu choice"], 1)
