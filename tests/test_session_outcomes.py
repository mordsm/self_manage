import unittest
from inspect import signature

from fastapi import HTTPException

from app_old.db.models import ActionLog
from app_old.db.repo.logs_repo import create_action_log
from training_runtime.api.routes.session import (
    LogCreateDTO,
    _forge_exercise_payload,
    _validate_log_request,
)


class SessionOutcomeTests(unittest.TestCase):
    def test_action_log_contains_outcome_and_safety_columns(self):
        columns = set(ActionLog.__table__.columns.keys())

        self.assertTrue(
            {
                "outcome_metric",
                "expected_direction",
                "measurement_before",
                "measurement_after",
                "safety_issue",
                "safety_feedback",
            }.issubset(columns)
        )

    def test_active_log_repository_accepts_outcome_fields(self):
        parameters = signature(create_action_log).parameters

        self.assertIn("measurement_before", parameters)
        self.assertIn("measurement_after", parameters)
        self.assertIn("safety_issue", parameters)

    def test_accepts_complete_measurement_pair(self):
        request = LogCreateDTO(
            completed=True,
            minutes=6,
            outcome_metric="stress",
            expected_direction="decrease",
            measurement_before=7,
            measurement_after=4,
        )

        _validate_log_request(request)

    def test_rejects_partial_measurement_pair(self):
        request = LogCreateDTO(
            completed=True,
            minutes=6,
            outcome_metric="stress",
            expected_direction="decrease",
            measurement_before=7,
        )

        with self.assertRaisesRegex(
            HTTPException, "measurement_before_and_after"
        ):
            _validate_log_request(request)

    def test_requires_safety_feedback(self):
        request = LogCreateDTO(
            completed=False,
            minutes=2,
            safety_issue=True,
        )

        with self.assertRaisesRegex(HTTPException, "safety_feedback_required"):
            _validate_log_request(request)

    def test_builds_agent_forge_payload_from_real_session_fields(self):
        exercise = type(
            "ExerciseStub",
            (),
            {
                "id": 9,
                "slug": "extended-exhale",
                "label": "Extended Exhale",
                "minutes_default": 6,
                "measurement": "Rate stress",
                "score_prompt": None,
                "notes": "Stop if dizzy.",
            },
        )()
        plan_item = type(
            "PlanItemStub",
            (),
            {
                "exercise": exercise,
                "domain": type("DomainStub", (), {"slug": "breathing"})(),
                "domain_id": 4,
                "kind": "mental",
                "minutes_planned": 6,
            },
        )()
        request = LogCreateDTO(
            completed=True,
            minutes=6,
            notes="Felt calmer",
            outcome_metric="stress",
            expected_direction="decrease",
            measurement_before=7,
            measurement_after=4,
        )

        payload = _forge_exercise_payload(plan_item, request)

        self.assertEqual(payload["exercise"]["target_metric"], "stress")
        self.assertEqual(payload["exercise"]["expected_direction"], "decrease")
        self.assertEqual(payload["outcome"]["before_value"], 7)
        self.assertEqual(payload["outcome"]["after_value"], 4)


if __name__ == "__main__":
    unittest.main()
