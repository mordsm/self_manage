from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field


router = APIRouter(tags=["assessment-insights"])
PROJECT_ROOT = Path(__file__).resolve().parents[3]
INBOX_PATH = PROJECT_ROOT / ".data" / "assessment_insights.jsonl"


class AssessmentInsightPayload(BaseModel):
    source: str = "personal_assessment"
    review_id: int
    review_type: str
    period: dict[str, str]
    overall_score: float | None = None
    scores: dict[str, float | None] = Field(default_factory=dict)
    work_topics: list[dict[str, Any]] = Field(default_factory=list)
    recommendations: list[dict[str, Any]] = Field(default_factory=list)
    evidence: dict[str, Any] = Field(default_factory=dict)


@router.post("/api/assessment-insights")
def receive_assessment_insight(payload: AssessmentInsightPayload):
    INBOX_PATH.parent.mkdir(parents=True, exist_ok=True)
    record = payload.model_dump()
    record["received_at"] = datetime.now(timezone.utc).isoformat()
    with INBOX_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    return {
        "status": "accepted",
        "review_id": payload.review_id,
        "work_topics": len(payload.work_topics),
        "recommendations": len(payload.recommendations),
    }


@router.get("/api/assessment-insights/latest")
def latest_assessment_insights(limit: int = 10):
    if not INBOX_PATH.exists():
        return {"items": []}
    rows = INBOX_PATH.read_text(encoding="utf-8").splitlines()
    items = [json.loads(row) for row in rows[-max(1, min(limit, 50)):]]
    items.reverse()
    return {"items": items}
