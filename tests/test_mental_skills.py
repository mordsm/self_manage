import unittest
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app_old.db.base import Base
from app_old.db.models import (
    MentalMuscleMapEntry,
    MentalSessionEvent,
    MentalSkill,
    MentalTrainingSession,
)
from training_runtime.services import mental_skills
from training_runtime.api.routes.mental_skills import verify_actions_api_key


class MentalSkillsTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(
            self.engine,
            tables=[
                table
                for table in Base.metadata.sorted_tables
                if table.name.startswith("mental_")
            ],
        )
        self.Session = sessionmaker(bind=self.engine)

    def test_seed_creates_mvp_skills_and_exercises(self):
        with self.Session() as db:
            mental_skills.ensure_seed_data(db)
            skills = db.query(MentalSkill).all()

            self.assertEqual({skill.code for skill in skills}, {"PAUSE", "FRUSTRATION_TOLERANCE", "AROUSAL_REGULATION"})
            self.assertGreaterEqual(sum(len(skill_data["exercises"]) for skill_data in mental_skills.MVP_SKILLS), 9)

    def test_resolves_first_user_from_display_name(self):
        with self.Session() as db:
            result = mental_skills.resolve_identity(db, display_name="Moshe")

            self.assertEqual(result["status"], "resolved")
            self.assertEqual(result["display_name"], "Moshe")

    def test_alias_resolution_is_user_scoped(self):
        with self.Session() as db:
            user = mental_skills.ensure_user(db, "Moshe", aliases=["Mo"])
            mental_skills.ensure_user(db, "Sara")

            result = mental_skills.resolve_identity(db, alias="mo")
            context = mental_skills.user_context(db, int(result["user_id"]))

            self.assertEqual(result["status"], "resolved")
            self.assertEqual(int(result["user_id"]), user.id)
            self.assertEqual(context["display_name"], "Moshe")

    def test_recommendation_and_session_completion_updates_muscle_map(self):
        with self.Session() as db:
            user = mental_skills.ensure_user(db, "Moshe")
            rec = mental_skills.recommendation(db, user.id)
            started = mental_skills.start_session(
                db,
                user_id=user.id,
                skill_id=int(rec["skill_id"]),
                exercise_id=int(rec["exercise_id"]),
                challenge_intensity=5,
            )
            mental_skills.add_session_event(
                db,
                int(started["id"]),
                "baseline_response",
                {"urge": "reply fast"},
            )
            done = mental_skills.complete_session(
                db,
                int(started["id"]),
                summary="Paused briefly before answering.",
                metrics={"before": 6, "after": 4},
            )

            session = db.get(MentalTrainingSession, int(started["id"]))
            events = db.query(MentalSessionEvent).filter_by(session_id=session.id).all()
            entry = db.query(MentalMuscleMapEntry).filter_by(user_id=user.id, skill_id=session.skill_id).one()

            self.assertTrue(done["ok"])
            self.assertEqual(session.status, "completed")
            self.assertEqual(session.challenge_intensity, 2)
            self.assertEqual(len(events), 1)
            self.assertEqual(entry.sessions_count, 1)
            self.assertEqual(entry.recent_performance, {"before": 6, "after": 4})

    def test_session_script_returns_structured_training_flow(self):
        with self.Session() as db:
            user = mental_skills.ensure_user(db, "Moshe")
            rec = mental_skills.recommendation(db, user.id)
            script = mental_skills.session_script(
                db,
                user_id=user.id,
                skill_id=int(rec["skill_id"]),
                exercise_id=int(rec["exercise_id"]),
                challenge_intensity=5,
            )

            step_ids = [step["id"] for step in script["steps"]]

            self.assertEqual(script["display_name"], "Moshe")
            self.assertEqual(script["challenge_intensity"], 2)
            self.assertEqual(script["skill"]["code"], "PAUSE")
            self.assertIn("baseline", step_ids)
            self.assertIn("micro_skill", step_ids)
            self.assertIn("retest", step_ids)
            self.assertEqual(script["steps"][3]["tool_name"], "three_second_gap")

    def test_next_training_plan_bundles_context_recommendation_script_and_start_payload(self):
        with self.Session() as db:
            user = mental_skills.ensure_user(db, "Moshe")
            plan = mental_skills.next_training_plan(db, user.id)

            self.assertEqual(plan["context"]["display_name"], "Moshe")
            self.assertEqual(plan["recommendation"]["skill_code"], "PAUSE")
            self.assertEqual(plan["session_script"]["skill"]["code"], "PAUSE")
            self.assertEqual(plan["start_session_request"]["user_id"], user.id)
            self.assertEqual(
                plan["start_session_request"]["skill_id"],
                int(plan["recommendation"]["skill_id"]),
            )

    def test_actions_api_key_is_optional_in_local_dev(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertIsNone(verify_actions_api_key(None))

    def test_actions_api_key_accepts_bearer_token(self):
        with patch.dict("os.environ", {"MENTAL_SKILLS_ACTIONS_API_KEY": "secret"}, clear=True):
            self.assertIsNone(verify_actions_api_key("Bearer secret"))

    def test_actions_api_key_rejects_wrong_token(self):
        with patch.dict("os.environ", {"MENTAL_SKILLS_ACTIONS_API_KEY": "secret"}, clear=True):
            with self.assertRaisesRegex(HTTPException, "invalid_actions_api_key"):
                verify_actions_api_key("Bearer wrong")

    def test_app_registers_mental_skills_routes(self):
        from app_old.main import app

        paths = {getattr(route, "path", "") for route in app.routes}

        self.assertIn("/api/mental-skills/identity/resolve", paths)
        self.assertIn("/api/mental-skills/skills", paths)
        self.assertIn("/api/mental-skills/training/next", paths)
        self.assertIn("/api/mental-skills/training/session-script", paths)
        self.assertIn("/api/mental-skills/sessions/start", paths)


if __name__ == "__main__":
    unittest.main()
