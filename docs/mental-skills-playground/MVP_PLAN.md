# Mental Skills Playground - MVP Plan

## Phase 0 - Planning

Done when:

- Architecture documents exist.
- Premortem exists.
- OpenAPI draft exists.
- Custom GPT instructions exist.

## Phase 1 - Compass Backend Skeleton

- Add a Compass/Self-Manage mental-skills route module.
- Use the existing FastAPI runtime.
- Use existing PostgreSQL via current `DATABASE_URL`.
- Add Alembic migration for mental-skill tables.
- Seed a small known-user registry or map to the existing Compass profile/user concept.
- Add lightweight MVP identity resolution by display name/alias.
- Ensure every query is scoped by resolved user id.
- Seed three MVP skills.
- Seed 3-5 exercise/scenario templates per skill.
- Add sessions/events tables.
- Add API key protection for GPT Actions in MVP.

Status: implemented as first skeleton.

Implementation files:

- `app_old/db/models.py`
- `alembic/versions/b1d2f3a4c5e6_add_mental_skills_playground.py`
- `training_runtime/services/mental_skills.py`
- `training_runtime/api/routes/mental_skills.py`
- `tests/test_mental_skills.py`

## Phase 2 - Training Script Engine

- Add deterministic session scripts for baseline, one micro-skill, retest, and debrief.
- Keep generated GPT wording inside backend-approved structure.
- Return event names so the GPT knows what to persist at each step.

Status: implemented for MVP skills as `GET /api/mental-skills/training/session-script`.

## Phase 2 - Training Engine

- Deterministic recommendation rules.
- Three MVP skills.
- 3-5 exercise templates per skill.
- Challenge intensity levels 1-2 only.
- Stop and overload handling.

## Phase 3 - Custom GPT Actions Integration

- Implement OpenAPI endpoints.
- Configure Custom GPT Actions.
- Test get context, start session, add event, complete session.

## Phase 4 - Memory and Progress

- Session summaries.
- Skill history.
- Muscle map.
- Simple progress indicators.

## Phase 5 - Field Mode Stub

- Allow manual field observations through GPT Actions.
- Do not implement notifications yet.

## Future

- Add COGNITIVE_FLEXIBILITY.
- Replace name/alias resolution with real Compass authentication.
- Add app-based check-ins.
- Add richer interactive simulations.
