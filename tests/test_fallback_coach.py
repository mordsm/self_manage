from datetime import datetime, timezone
import tempfile
import unittest
from pathlib import Path

from training_runtime.services.fallback_coach import (
    claim, history, init_config, load_config, quiet, release, save_reply, validate_config
)

class CoachFallbackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.now = datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc)
        self.cfg = validate_config({"enabled": True, "checkpoints":[{"at":"12:00","kind":"checkin"}]})
    def tearDown(self):
        self.tmp.cleanup()
    def test_opt_in_and_private_config(self):
        init_config(self.home)
        self.assertFalse(load_config(self.home)["enabled"])
        self.assertIsNone(claim(self.home, load_config(self.home), self.now))
    def test_claim_deduplicates(self):
        event = claim(self.home, self.cfg, self.now)
        self.assertIsNotNone(event)
        self.assertIsNone(claim(self.home, self.cfg, self.now))
        self.assertEqual(len(history(self.home)), 1)
    def test_quiet_all_day(self):
        cfg = validate_config({**self.cfg, "quiet_windows":[{"days":[0],"from":"00:00","to":"24:00"}]})
        self.assertTrue(quiet(self.now, cfg))
        self.assertIsNone(claim(self.home, cfg, self.now))
    def test_defer_without_new_time_is_rejected(self):
        event = claim(self.home, self.cfg, self.now)
        with self.assertRaises(ValueError):
            save_reply(self.home,self.cfg,event["event_id"],status="deferred",notes="",now=self.now)
        self.assertEqual(history(self.home)[0]["status"],"pending")
    def test_defer_creates_one_follow_up_and_retry_is_safe(self):
        event = claim(self.home, self.cfg, self.now)
        kwargs = dict(status="deferred",notes="busy",commitment="practice",at="14:00",now=self.now)
        self.assertTrue(save_reply(self.home,self.cfg,event["event_id"],**kwargs))
        self.assertFalse(save_reply(self.home,self.cfg,event["event_id"],**kwargs))
        self.assertEqual(len(history(self.home)),2)
        self.assertIsNone(claim(self.home,self.cfg,self.now))
        follow_up = claim(self.home,self.cfg,self.now.replace(hour=14))
        self.assertEqual(follow_up["kind"],"commitment")
    def test_critical_or_substitute_needs_reason(self):
        event = claim(self.home,self.cfg,self.now)
        with self.assertRaises(ValueError):
            save_reply(self.home,self.cfg,event["event_id"],status="substituted",notes="",now=self.now)
    def test_closed_window_is_not_completion(self):
        event = claim(self.home,self.cfg,self.now)
        release(self.home,event["event_id"])
        self.assertIsNone(claim(self.home,self.cfg,self.now))
        self.assertEqual(history(self.home)[0]["status"],"pending")
    def test_reject_missed_checkpoint(self):
        self.assertIsNone(claim(self.home,self.cfg,self.now.replace(hour=15)))
    def test_ratings_and_source(self):
        event = claim(self.home,self.cfg,self.now)
        save_reply(self.home,self.cfg,event["event_id"],status="done",notes="ok",ratings={"effort":2,"complexity":1,"interest":2},now=self.now)
        record=history(self.home)[0]
        self.assertEqual(record["result"]["source"],"self_report")
        self.assertEqual(record["result"]["ratings"]["complexity"],1)

if __name__ == "__main__":
    unittest.main()
