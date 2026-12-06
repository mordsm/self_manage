from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from urllib.parse import urlencode

from fastapi import HTTPException

from training_runtime.api.routes import miniapp


def signed_init_data(token: str, user_id: int) -> str:
    fields = {
        "auth_date": str(int(time.time())),
        "query_id": "test-query",
        "user": json.dumps({"id": user_id, "first_name": f"User {user_id}"}, separators=(",", ":")),
    }
    data_check_string = "\n".join(f"{key}={fields[key]}" for key in sorted(fields))
    secret_key = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


class MiniAppTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        miniapp.PROGRESS_DB = root / "progress.db"
        miniapp.DAILY_FILE = root / "daily.json"
        miniapp.STATIC_IMG_DIR = root / "img"
        miniapp.STATIC_IMG_DIR.mkdir()
        miniapp.DAILY_FILE.write_text(
            json.dumps(
                {
                    "date": "2026-10-29",
                    "exercises": [
                        {
                            "id": 1,
                            "plan_item_id": 101,
                            "category": "mental",
                            "title": "נשימה רגועה",
                            "minutes": 2,
                            "speech_text": "שאיפה ארבע שניות. נשיפה שש שניות.",
                            "visual_asset": "breathing.png",
                        },
                        {
                            "id": 2,
                            "category": "cognitive",
                            "title": "סוג חדש לחלוטין",
                            "minutes": 1,
                            "speech_text": "בצע הוראה חדשה שלא היתה מוכרת לאפליקציה.",
                        },
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        self.token = "123456:TEST_TOKEN"
        os.environ["TELEGRAM_BOT_TOKEN"] = self.token
        os.environ["SELF_MANAGE_MINIAPP_SOURCE"] = "json"
        os.environ.pop("SELF_MANAGE_MINIAPP_DEV_MODE", None)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()
        os.environ.pop("TELEGRAM_BOT_TOKEN", None)
        os.environ.pop("SELF_MANAGE_MINIAPP_SOURCE", None)

    def test_rejects_forged_telegram_data(self) -> None:
        with self.assertRaises(HTTPException) as raised:
            miniapp.bootstrap(miniapp.BootstrapRequest(init_data="user=x&hash=bad"))
        self.assertEqual(raised.exception.status_code, 401)

    def test_dynamic_workout_and_unknown_type_fallback(self) -> None:
        payload = miniapp.bootstrap(
            miniapp.BootstrapRequest(init_data=signed_init_data(self.token, 10))
        )
        workout = payload["workout"]
        self.assertEqual(len(workout["exercises"]), 2)
        self.assertEqual(workout["exercises"][0]["interaction_kind"], "breathing")
        self.assertEqual(workout["exercises"][1]["interaction_kind"], "guided")
        self.assertTrue(workout["exercises"][0]["timeline"])
        self.assertEqual(workout["exercises"][0]["media"][0]["url"], "/static/img/breathing.png")

    def test_slug_image_is_attached_when_database_media_is_empty(self) -> None:
        (miniapp.STATIC_IMG_DIR / "on_demand_focus_drill.png").write_bytes(b"png")
        miniapp.DAILY_FILE.write_text(
            json.dumps(
                {
                    "date": "2026-10-29",
                    "exercises": [
                        {
                            "id": 3,
                            "slug": "focus-drill",
                            "category": "cognitive",
                            "title": "תרגיל מיקוד",
                            "minutes": 1,
                            "speech_text": "הנחיה",
                            "media": [],
                        }
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        payload = miniapp.bootstrap(
            miniapp.BootstrapRequest(init_data=signed_init_data(self.token, 10))
        )

        self.assertEqual(
            payload["workout"]["exercises"][0]["media"][0]["url"],
            "/static/img/on_demand_focus_drill.png",
        )

    def test_natural_voice_configuration_uses_hebrew_neural_voice(self) -> None:
        self.assertEqual(miniapp.TTS_VOICE, "he-IL-HilaNeural")
        self.assertEqual(miniapp.TTS_MEDIA_TYPE, "audio/mpeg")

    def test_physical_and_focus_exercises_with_breathing_cues_keep_their_images(self) -> None:
        hip = {
            "category": "physical",
            "title": "Hip openers",
            "speech_text": "נשימה איטית לאורך כל התרגיל.",
        }
        distraction = {
            "category": "cognitive",
            "title": "Distraction control drill",
            "speech_text": "נשימה אחת איטית ואז חזור למשימה.",
        }
        breathing = {
            "category": "mental",
            "title": "Box breathing 4x4",
            "speech_text": "שאיפה ונשיפה",
        }
        self.assertEqual(miniapp._interaction_kind(hip), "movement")
        self.assertEqual(miniapp._interaction_kind(distraction), "guided")
        self.assertEqual(miniapp._interaction_kind(breathing), "breathing")

    def test_repeated_timed_interval_is_expanded_to_exact_number_of_rounds(self) -> None:
        timeline = miniapp._steps(
            {
                "how_to": [
                    "בחר תבנית יד ורגל.",
                    "בצע 45 שניות עבודה, 15 שניות מנוחה.",
                    "חזור 6 פעמים.",
                    "שמור תנועה נקייה לפני מהירות.",
                ],
                "duration_seconds": 360,
            }
        )
        self.assertEqual(len(timeline), 12)
        self.assertEqual([step["duration_seconds"] for step in timeline], [45, 15] * 6)
        self.assertEqual([step["at_seconds"] for step in timeline], [0, 45, 60, 105, 120, 165, 180, 225, 240, 285, 300, 345])
        self.assertIn("סבב 6 מתוך 6", timeline[-1]["instruction"])

    def test_each_side_duration_creates_two_exact_segments(self) -> None:
        timeline = miniapp._steps(
            {
                "how_to": ["עמידת מכרעה 60 שניות בכל צד."],
                "duration_seconds": 120,
            }
        )
        self.assertEqual([step["duration_seconds"] for step in timeline], [60, 60])
        self.assertEqual([step["at_seconds"] for step in timeline], [0, 60])
        self.assertIn("צד ראשון", timeline[0]["instruction"])
        self.assertIn("צד שני", timeline[1]["instruction"])

    def test_dosage_and_progression_text_do_not_create_extra_timed_rounds(self) -> None:
        timeline = miniapp._steps(
            {
                "how_to": [
                    "רד במשך 3 שניות והתרומם במשך 2 שניות.",
                    "חזור 5 פעמים.",
                    "מינון: התחל ב־5–8 חזרות והתקדם ל־15–20 חזרות, 3 פעמים בשבוע.",
                    "התקדמות: בשבוע השלישי הארך את ההחזקה ל־10 שניות.",
                ],
                "duration_seconds": 180,
            }
        )
        self.assertEqual([step["duration_seconds"] for step in timeline], [3, 2] * 5)
        self.assertEqual(timeline[-1]["at_seconds"], 23)

    def test_dashboard_is_available_only_to_allowlisted_telegram_user(self) -> None:
        original_loader = miniapp.dashboard_data
        original_allowed = os.environ.get("SELF_MANAGE_DASHBOARD_TELEGRAM_IDS")
        os.environ["SELF_MANAGE_DASHBOARD_TELEGRAM_IDS"] = "11"
        miniapp.dashboard_data = lambda force=False: {
            "generated_at": "now",
            "sections": {"trello": {"status": "ok", "items": [], "count": 0}},
        }
        try:
            allowed = asyncio.run(
                miniapp.dashboard(
                    miniapp.DashboardRequest(init_data=signed_init_data(self.token, 11))
                )
            )
            self.assertEqual(allowed["sections"]["trello"]["status"], "ok")
            with self.assertRaises(HTTPException) as rejected:
                asyncio.run(
                    miniapp.dashboard(
                        miniapp.DashboardRequest(init_data=signed_init_data(self.token, 12))
                    )
                )
            self.assertEqual(rejected.exception.status_code, 403)
        finally:
            miniapp.dashboard_data = original_loader
            if original_allowed is None:
                os.environ.pop("SELF_MANAGE_DASHBOARD_TELEGRAM_IDS", None)
            else:
                os.environ["SELF_MANAGE_DASHBOARD_TELEGRAM_IDS"] = original_allowed

    def test_progress_is_isolated_per_telegram_user(self) -> None:
        user_one = signed_init_data(self.token, 11)
        user_two = signed_init_data(self.token, 22)
        saved = miniapp.save_progress(
            miniapp.ProgressEventRequest(
                init_data=user_one,
                workout_date="2026-10-29",
                exercise_id="101",
                event_type="completed",
                elapsed_seconds=120,
                result={"score": 1},
            )
        )
        self.assertTrue(saved["ok"])

        first = miniapp.bootstrap(miniapp.BootstrapRequest(init_data=user_one))
        second = miniapp.bootstrap(miniapp.BootstrapRequest(init_data=user_two))
        self.assertEqual(len(first["progress"]), 1)
        self.assertEqual(second["progress"], [])


if __name__ == "__main__":
    unittest.main()
