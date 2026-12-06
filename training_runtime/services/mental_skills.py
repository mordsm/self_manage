from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app_old.db.models import (
    MentalMuscleMapEntry,
    MentalObservation,
    MentalPattern,
    MentalReflection,
    MentalSessionEvent,
    MentalSessionSummary,
    MentalSkill,
    MentalSkillExercise,
    MentalTrainingSession,
    MentalUser,
    MentalUserIdentityClaim,
)


MVP_SKILLS: list[dict[str, Any]] = [
    {
        "code": "PAUSE",
        "name": "Pause",
        "description": "Create a small space between stimulus and response.",
        "exercises": [
            ("three-second-gap", "Three second gap", "Notice the urge to respond, wait three seconds, then choose.", "waiting"),
            ("reply-delay", "Reply delay drill", "Practice delaying a reply long enough to notice the first impulse.", "waiting"),
            ("one-breath-before-action", "One breath before action", "Take one full breath before the next action.", "pause"),
        ],
    },
    {
        "code": "FRUSTRATION_TOLERANCE",
        "name": "Frustration tolerance",
        "description": "Stay stable when something is delayed, broken, or does not work immediately.",
        "exercises": [
            ("minor-delay", "Minor delay", "Meet a short delay and track the impulse to push harder.", "delay"),
            ("changed-instruction", "Changed instruction", "Handle a small rule change without escalating effort.", "uncertainty"),
            ("small-error-repair", "Small error repair", "Notice a minor mistake and repair it with one next step.", "mistake"),
        ],
    },
    {
        "code": "AROUSAL_REGULATION",
        "name": "Arousal regulation",
        "description": "Notice activation in the body, regulate gently, and notice what changed.",
        "exercises": [
            ("body-signal-scan", "Body signal scan", "Ask what is happening in the body before naming the emotion.", "body_notice"),
            ("long-exhale", "Long exhale", "Use one longer exhale and compare body state before and after.", "breath"),
            ("notice-regulate-notice", "Notice regulate notice", "Notice activation, regulate for one minute, and notice change.", "regulation"),
        ],
    },
]


def normalize_identity(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().casefold())


def ensure_seed_data(db: Session) -> None:
    for skill_data in MVP_SKILLS:
        skill = db.scalar(select(MentalSkill).where(MentalSkill.code == skill_data["code"]))
        if not skill:
            skill = MentalSkill(
                code=skill_data["code"],
                name=skill_data["name"],
                description=skill_data["description"],
                is_active=True,
            )
            db.add(skill)
            db.flush()

        for slug, title, description, challenge_type in skill_data["exercises"]:
            existing = db.scalar(
                select(MentalSkillExercise).where(
                    MentalSkillExercise.skill_id == skill.id,
                    MentalSkillExercise.slug == slug,
                )
            )
            if existing:
                continue
            db.add(
                MentalSkillExercise(
                    skill_id=skill.id,
                    slug=slug,
                    title=title,
                    description=description,
                    challenge_type=challenge_type,
                    min_level=1,
                    max_level=2,
                    template={
                        "baseline": "Create a short low-intensity practice prompt.",
                        "retest": "Create a comparable second prompt after one micro-skill.",
                    },
                    safety={
                        "max_mvp_intensity": 2,
                        "stop_rule": "Stop immediately when the user asks to stop.",
                    },
                    is_active=True,
                )
            )
    db.commit()


def ensure_user(db: Session, display_name: str, aliases: list[str] | None = None) -> MentalUser:
    normalized = normalize_identity(display_name)
    user = db.scalar(select(MentalUser).where(MentalUser.normalized_display_name == normalized))
    if user:
        return user
    user = MentalUser(
        display_name=display_name.strip(),
        normalized_display_name=normalized,
        aliases=aliases or [],
    )
    db.add(user)
    db.flush()
    db.add(
        MentalUserIdentityClaim(
            user_id=user.id,
            claim_type="display_name",
            claim_value=normalized,
            confidence=1,
        )
    )
    db.commit()
    db.refresh(user)
    return user


def resolve_identity(db: Session, display_name: str | None = None, alias: str | None = None) -> dict[str, Any]:
    ensure_seed_data(db)
    raw = (display_name or alias or "").strip()
    if not raw:
        return {
            "status": "not_found",
            "candidates": [],
            "clarification_prompt": "Who is training now?",
        }

    normalized = normalize_identity(raw)
    users = db.scalars(select(MentalUser)).all()
    matches = [
        user
        for user in users
        if user.normalized_display_name == normalized
        or normalized in {normalize_identity(str(item)) for item in (user.aliases or [])}
    ]

    if not matches and len(users) == 0:
        user = ensure_user(db, raw)
        matches = [user]

    if len(matches) == 1:
        user = matches[0]
        return {
            "status": "resolved",
            "user_id": str(user.id),
            "display_name": user.display_name,
            "candidates": [],
            "clarification_prompt": None,
        }
    if len(matches) > 1:
        return {
            "status": "ambiguous",
            "candidates": [{"user_id": str(user.id), "display_name": user.display_name} for user in matches],
            "clarification_prompt": "I found more than one matching user. Which one is training now?",
        }
    return {
        "status": "not_found",
        "candidates": [{"user_id": str(user.id), "display_name": user.display_name} for user in users],
        "clarification_prompt": "I do not know this user yet. Which existing profile should I use?",
    }


def list_users(db: Session) -> list[dict[str, Any]]:
    return [
        {"user_id": str(user.id), "display_name": user.display_name, "aliases": user.aliases or []}
        for user in db.scalars(select(MentalUser).order_by(MentalUser.display_name.asc())).all()
    ]


def list_skills(db: Session) -> list[dict[str, Any]]:
    ensure_seed_data(db)
    return [
        {
            "id": str(skill.id),
            "code": skill.code,
            "name": skill.name,
            "description": skill.description,
        }
        for skill in db.scalars(select(MentalSkill).where(MentalSkill.is_active == True).order_by(MentalSkill.id)).all()
    ]


def _get_user(db: Session, user_id: int) -> MentalUser:
    user = db.get(MentalUser, user_id)
    if not user:
        raise ValueError("user_not_found")
    return user


def user_context(db: Session, user_id: int) -> dict[str, Any]:
    ensure_seed_data(db)
    user = _get_user(db, user_id)
    entries = db.scalars(
        select(MentalMuscleMapEntry).where(MentalMuscleMapEntry.user_id == user.id)
    ).all()
    return {
        "user_id": str(user.id),
        "display_name": user.display_name,
        "coach_style": user.coach_style,
        "current_focus": "MVP mental skill training",
        "caution_notes": ["Use low-intensity challenges only.", "Stop immediately if the user asks to stop."],
        "skill_snapshot": [
            {
                "skill_id": str(entry.skill_id),
                "level": entry.current_training_level,
                "trend": entry.trend,
                "last_trained_at": entry.last_trained_at.isoformat() if entry.last_trained_at else None,
            }
            for entry in entries
        ],
    }


def recommendation(db: Session, user_id: int) -> dict[str, Any]:
    ensure_seed_data(db)
    user = _get_user(db, user_id)
    skills = db.scalars(select(MentalSkill).where(MentalSkill.is_active == True).order_by(MentalSkill.id)).all()
    entries = {
        entry.skill_id: entry
        for entry in db.scalars(select(MentalMuscleMapEntry).where(MentalMuscleMapEntry.user_id == user.id)).all()
    }
    selected = min(skills, key=lambda skill: (entries.get(skill.id).sessions_count if entries.get(skill.id) else 0, skill.id))
    entry = entries.get(selected.id)
    intensity = 1 if not entry or entry.sessions_count < 3 else min(2, entry.current_training_level)
    exercise = db.scalar(
        select(MentalSkillExercise)
        .where(
            MentalSkillExercise.skill_id == selected.id,
            MentalSkillExercise.is_active == True,
            MentalSkillExercise.min_level <= intensity,
            MentalSkillExercise.max_level >= intensity,
        )
        .order_by(MentalSkillExercise.id)
    )
    return {
        "skill_id": str(selected.id),
        "skill_code": selected.code,
        "exercise_id": str(exercise.id) if exercise else None,
        "exercise_title": exercise.title if exercise else None,
        "challenge_intensity": intensity,
        "reason": "Lowest completed MVP skill count.",
        "safety_note": "Keep the challenge low-intensity and stop on request.",
    }


def session_script(
    db: Session,
    *,
    user_id: int,
    skill_id: int,
    exercise_id: int | None = None,
    challenge_intensity: int = 1,
) -> dict[str, Any]:
    user = _get_user(db, user_id)
    skill = db.get(MentalSkill, skill_id)
    if not skill:
        raise ValueError("skill_not_found")

    intensity = max(1, min(2, int(challenge_intensity or 1)))
    exercise = db.get(MentalSkillExercise, exercise_id) if exercise_id else None
    if exercise and exercise.skill_id != skill.id:
        raise ValueError("exercise_skill_mismatch")
    if not exercise:
        exercise = db.scalar(
            select(MentalSkillExercise)
            .where(
                MentalSkillExercise.skill_id == skill.id,
                MentalSkillExercise.is_active == True,
                MentalSkillExercise.min_level <= intensity,
                MentalSkillExercise.max_level >= intensity,
            )
            .order_by(MentalSkillExercise.id)
        )
    if not exercise:
        raise ValueError("exercise_not_found")

    micro_skill = _micro_skill_for(skill.code)
    return {
        "user_id": str(user.id),
        "display_name": user.display_name,
        "skill": {
            "id": str(skill.id),
            "code": skill.code,
            "name": skill.name,
        },
        "exercise": {
            "id": str(exercise.id),
            "slug": exercise.slug,
            "title": exercise.title,
            "description": exercise.description,
            "challenge_type": exercise.challenge_type,
        },
        "challenge_intensity": intensity,
        "coach_constraints": [
            "Ask one question at a time.",
            "Do not diagnose or interpret the user as a person.",
            "Teach exactly one micro-skill.",
            "Stop immediately if the user asks to stop.",
        ],
        "steps": [
            {
                "id": "opening",
                "coach_prompt": f"Let's train {skill.name} with a short practice round.",
                "save_event": None,
            },
            {
                "id": "baseline",
                "coach_prompt": _baseline_prompt(skill.code, exercise.challenge_type, intensity),
                "save_event": "baseline_response",
            },
            {
                "id": "reflection",
                "coach_prompt": "What was the first impulse, body signal, or thought that showed up?",
                "save_event": "reflection",
            },
            {
                "id": "micro_skill",
                "coach_prompt": micro_skill["prompt"],
                "tool_name": micro_skill["name"],
                "save_event": "micro_skill",
            },
            {
                "id": "retest",
                "coach_prompt": _retest_prompt(skill.code, exercise.challenge_type, intensity),
                "save_event": "retest_response",
            },
            {
                "id": "debrief",
                "coach_prompt": "Compare the two rounds gently. What changed, even a little?",
                "save_event": "note",
            },
        ],
        "completion_guidance": {
            "summary_style": "Short, cautious, training-indicator language only.",
            "next_step": "Suggest one tiny transfer mission for daily life.",
        },
    }


def next_training_plan(db: Session, user_id: int) -> dict[str, Any]:
    rec = recommendation(db, user_id)
    script = session_script(
        db,
        user_id=user_id,
        skill_id=int(rec["skill_id"]),
        exercise_id=int(rec["exercise_id"]) if rec.get("exercise_id") else None,
        challenge_intensity=int(rec["challenge_intensity"]),
    )
    context = user_context(db, user_id)
    return {
        "context": context,
        "recommendation": rec,
        "session_script": script,
        "start_session_request": {
            "user_id": user_id,
            "skill_id": int(rec["skill_id"]),
            "exercise_id": int(rec["exercise_id"]) if rec.get("exercise_id") else None,
            "mode": "training",
            "challenge_intensity": int(rec["challenge_intensity"]),
        },
    }


def _micro_skill_for(skill_code: str) -> dict[str, str]:
    if skill_code == "PAUSE":
        return {
            "name": "three_second_gap",
            "prompt": "Micro-skill: when the urge to respond appears, silently count three seconds before choosing the next action.",
        }
    if skill_code == "FRUSTRATION_TOLERANCE":
        return {
            "name": "name_the_friction",
            "prompt": "Micro-skill: name the friction in plain words, then choose one small next action instead of pushing harder.",
        }
    if skill_code == "AROUSAL_REGULATION":
        return {
            "name": "long_exhale_check",
            "prompt": "Micro-skill: notice one body signal, take one longer exhale, then check what changed.",
        }
    return {
        "name": "notice_choose",
        "prompt": "Micro-skill: notice the first signal, pause briefly, then choose one small next action.",
    }


def _baseline_prompt(skill_code: str, challenge_type: str, intensity: int) -> str:
    if skill_code == "PAUSE":
        return "Baseline: imagine someone asks for an immediate answer while you are mid-task. What is your first natural response?"
    if skill_code == "FRUSTRATION_TOLERANCE":
        return "Baseline: imagine a simple tool fails twice while you are trying to finish quickly. What do you feel like doing first?"
    if skill_code == "AROUSAL_REGULATION":
        return "Baseline: pause for ten seconds and scan the body. What signal is most noticeable right now?"
    return f"Baseline level {intensity}: respond naturally to a low-intensity {challenge_type} scenario."


def _retest_prompt(skill_code: str, challenge_type: str, intensity: int) -> str:
    if skill_code == "PAUSE":
        return "Retest: now imagine a similar request for an immediate answer. Use the three-second gap, then say what you would do."
    if skill_code == "FRUSTRATION_TOLERANCE":
        return "Retest: imagine a similar small failure. Name the friction and choose one next action."
    if skill_code == "AROUSAL_REGULATION":
        return "Retest: scan again after the longer exhale. What changed in the body, if anything?"
    return f"Retest level {intensity}: try a comparable {challenge_type} scenario using the micro-skill."


def start_session(
    db: Session,
    *,
    user_id: int,
    skill_id: int,
    exercise_id: int | None,
    mode: str = "training",
    challenge_intensity: int = 1,
) -> dict[str, Any]:
    _get_user(db, user_id)
    intensity = max(1, min(2, int(challenge_intensity or 1)))
    session = MentalTrainingSession(
        user_id=user_id,
        skill_id=skill_id,
        mental_skill_exercise_id=exercise_id,
        mode=mode,
        challenge_intensity=intensity,
        status="active",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return {"id": str(session.id), "status": session.status, "skill_id": str(skill_id), "exercise_id": str(exercise_id) if exercise_id else None}


def add_session_event(db: Session, session_id: int, event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
    session = db.get(MentalTrainingSession, session_id)
    if not session:
        raise ValueError("session_not_found")
    event = MentalSessionEvent(session_id=session.id, event_type=event_type, payload=payload or {})
    db.add(event)
    if event_type in {"stop", "safety"}:
        session.status = "stopped"
        session.stopped_at = datetime.utcnow()
    db.commit()
    return {"ok": True, "session_status": session.status}


def complete_session(
    db: Session,
    session_id: int,
    *,
    summary: str,
    metrics: dict[str, Any] | None = None,
    next_step: str | None = None,
) -> dict[str, Any]:
    session = db.get(MentalTrainingSession, session_id)
    if not session:
        raise ValueError("session_not_found")
    session.status = "completed"
    session.completed_at = datetime.utcnow()
    db.add(
        MentalSessionSummary(
            session_id=session.id,
            summary_text=summary,
            metrics=metrics or {},
            next_step=next_step,
        )
    )
    entry = db.scalar(
        select(MentalMuscleMapEntry).where(
            MentalMuscleMapEntry.user_id == session.user_id,
            MentalMuscleMapEntry.skill_id == session.skill_id,
        )
    )
    if not entry:
        entry = MentalMuscleMapEntry(user_id=session.user_id, skill_id=session.skill_id)
        db.add(entry)
    entry.sessions_count = int(entry.sessions_count or 0) + 1
    entry.last_trained_at = session.completed_at
    entry.recent_performance = metrics or {}
    entry.trend = "insufficient_data" if entry.sessions_count < 3 else "watching"
    db.commit()
    return {"ok": True, "status": session.status}


def create_observation(db: Session, user_id: int, note: str, skill_id: int | None = None, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    _get_user(db, user_id)
    observation = MentalObservation(user_id=user_id, skill_id=skill_id, note=note, payload=payload or {})
    db.add(observation)
    db.commit()
    return {"ok": True, "id": str(observation.id)}


def create_reflection(db: Session, user_id: int, text: str, session_id: int | None = None, skill_id: int | None = None) -> dict[str, Any]:
    _get_user(db, user_id)
    reflection = MentalReflection(user_id=user_id, session_id=session_id, skill_id=skill_id, text=text)
    db.add(reflection)
    db.commit()
    return {"ok": True, "id": str(reflection.id)}


def patterns(db: Session, user_id: int) -> list[dict[str, Any]]:
    _get_user(db, user_id)
    return [
        {
            "id": str(pattern.id),
            "skill_id": str(pattern.skill_id) if pattern.skill_id else None,
            "pattern_type": pattern.pattern_type,
            "evidence_count": pattern.evidence_count,
            "summary": pattern.summary,
            "confidence": pattern.confidence,
        }
        for pattern in db.scalars(select(MentalPattern).where(MentalPattern.user_id == user_id)).all()
    ]


def progress(db: Session, user_id: int) -> dict[str, Any]:
    _get_user(db, user_id)
    sessions_count = db.scalar(
        select(func.count()).select_from(MentalTrainingSession).where(MentalTrainingSession.user_id == user_id)
    )
    completed_count = db.scalar(
        select(func.count()).select_from(MentalTrainingSession).where(
            MentalTrainingSession.user_id == user_id,
            MentalTrainingSession.status == "completed",
        )
    )
    return {
        "sessions_count": int(sessions_count or 0),
        "completed_sessions_count": int(completed_count or 0),
        "summary": "Training indicators only; not a psychological assessment.",
    }
