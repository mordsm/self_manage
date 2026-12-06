import tempfile
import unittest
from pathlib import Path


class TrainingRoutesTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmpdir.cleanup)

        from training_runtime.api.routes import training

        training.DB_PATH = Path(self.tmpdir.name) / "training.db"

    def test_saves_searches_and_reports_training_progress(self):
        from training_runtime.api.routes.training import (
            HistorySearch,
            TrainingSession,
            get_progress_review,
            load_training_context,
            save_training_session,
            search_training_history,
        )

        saved = save_training_session(
            TrainingSession(
                user_id="moshe",
                session_date="2026-08-30",
                session_type="reflection",
                event_summary="Paused before answering",
                trigger="family pressure",
                action_urge="explain quickly",
                practice_until_next_session="three breaths before reply",
                distress_before=7,
                distress_after=4,
            )
        )
        context = load_training_context("moshe")
        history = search_training_history(HistorySearch(user_id="moshe", query="paused"))
        progress = get_progress_review("moshe")

        self.assertTrue(saved["success"])
        self.assertEqual(context["program"]["session_number"], 2)
        self.assertEqual(context["recent_sessions"][0]["event_summary"], "Paused before answering")
        self.assertEqual(history["results"][0]["trigger"], "family pressure")
        self.assertEqual(progress["sessions_completed"], 1)
        self.assertEqual(progress["dominant_patterns"], ["family pressure"])
        self.assertEqual(progress["observed_improvements"], ["Distress moved from 7 to 4."])


if __name__ == "__main__":
    unittest.main()
