import tempfile
import unittest
from datetime import date as real_date
from pathlib import Path
from unittest.mock import patch

from training_runtime.services.on_demand_exercises import (
    OnDemandExercise,
    claim_next_pending_exercise,
    save_daily_file,
    trigger_next_exercise,
    _exercise_from_plan_item,
    _resolve_asset_path,
)


class OnDemandExerciseTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmpdir.cleanup)
        self.daily_file = Path(self.tmpdir.name) / "daily_exercises.json"

    def write_queue(self):
        save_daily_file(
            {
                "date": "2026-09-01",
                "exercises": [
                    OnDemandExercise(
                        id=1,
                        category="physical",
                        title="Balance",
                        speech_text="Stand steady.",
                        visual_asset="img/balance.png",
                    ).to_dict(),
                    OnDemandExercise(
                        id=2,
                        category="cognitive",
                        title="Memory",
                        speech_text="Repeat the sequence.",
                        visual_asset="memory.html",
                    ).to_dict(),
                ],
            },
            self.daily_file,
        )

    @patch("training_runtime.services.on_demand_exercises.date")
    def test_claim_next_pending_exercise_marks_only_first_item_completed(self, mock_date):
        mock_date.today.return_value = real_date(2026, 9, 1)
        self.write_queue()

        claimed = claim_next_pending_exercise(self.daily_file)
        payload = __import__("json").loads(self.daily_file.read_text(encoding="utf-8"))

        self.assertEqual(claimed["id"], 1)
        self.assertEqual(payload["exercises"][0]["status"], "completed")
        self.assertEqual(payload["exercises"][1]["status"], "pending")

    @patch("training_runtime.services.on_demand_exercises.date")
    def test_claim_cycles_back_to_first_exercise_after_queue_is_completed(self, mock_date):
        mock_date.today.return_value = real_date(2026, 9, 1)
        self.write_queue()

        claim_next_pending_exercise(self.daily_file)
        claim_next_pending_exercise(self.daily_file)
        claimed = claim_next_pending_exercise(self.daily_file)
        payload = __import__("json").loads(self.daily_file.read_text(encoding="utf-8"))

        self.assertEqual(claimed["id"], 1)
        self.assertEqual(payload["exercises"][0]["status"], "completed")
        self.assertEqual(payload["exercises"][1]["status"], "pending")

    @patch("training_runtime.services.on_demand_exercises.show_exercise_window")
    @patch("training_runtime.services.on_demand_exercises.speak_text")
    @patch("training_runtime.services.on_demand_exercises.date")
    def test_trigger_dispatches_claimed_exercise(self, mock_date, mock_speak, mock_window):
        mock_date.today.return_value = real_date(2026, 9, 1)
        self.write_queue()

        result = trigger_next_exercise(self.daily_file)

        self.assertTrue(result["triggered"])
        mock_window.assert_called_once()
        mock_speak.assert_called_once_with("Stand steady.")

    def test_plan_item_display_text_puts_each_instruction_on_its_own_line(self):
        exercise = _exercise_from_plan_item(
            {
                "plan_item_id": 7,
                "kind": "cognitive",
                "exercise": {
                    "id": 3,
                    "label": "Visual scan",
                    "notes": "Scan the room. Find five red objects.",
                    "how_to": ["Name them quietly.", "Return to your task."],
                    "minutes_default": 2,
                    "media": [],
                },
            }
        )

        self.assertEqual(
            exercise.display_text,
            "Scan the room.\nFind five red objects.\nName them quietly.\nReturn to your task.",
        )

    def test_plan_item_prefers_generated_on_demand_visual(self):
        exercise = _exercise_from_plan_item(
            {
                "plan_item_id": 8,
                "kind": "cognitive",
                "exercise": {
                    "id": 16,
                    "label": "Teach-back",
                    "media": [
                        {"url": "/static/img/teach_back.jpg"},
                        {"url": "/static/img/on_demand_teach_back.png"},
                    ],
                },
            }
        )

        self.assertEqual(exercise.visual_asset, "/static/img/on_demand_teach_back.png")

    def test_static_asset_path_resolves_under_static_root(self):
        path = _resolve_asset_path("/static/img/on_demand_teach_back.png")

        self.assertTrue(str(path).endswith("training_runtime\\web\\static\\img\\on_demand_teach_back.png"))

    def test_bad_static_file_uri_resolves_under_static_root(self):
        path = _resolve_asset_path("file:///C:/static/img/on_demand_teach_back.png")

        self.assertTrue(str(path).endswith("training_runtime\\web\\static\\img\\on_demand_teach_back.png"))


if __name__ == "__main__":
    unittest.main()
