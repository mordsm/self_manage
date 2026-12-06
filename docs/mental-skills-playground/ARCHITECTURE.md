# Mental Skills Playground - Architecture

## Purpose

Mental Skills Playground is a training system for meta-emotional and meta-cognitive skills. It is framed as a gym for mental muscles, not as therapy, diagnosis, or personality assessment.

The first product surface is a Custom GPT in ChatGPT. The durable product is a Compass module inside the existing Self-Manage backend: identity, persistence, deterministic training rules, progress model, safety state, and Actions API.

Core loop:

DISCOVER -> TRAIN -> RETEST -> TRANSFER -> LEARN

## System Components

1. Custom GPT coach

- Conversational interface.
- Generates short scenarios and wording.
- Asks reflection questions.
- Teaches one micro-skill per session.
- Calls backend Actions after the user's first message to load context and during the session to persist events.

2. Compass / Self-Manage backend API

- Lives inside the existing Compass Self-Manage project.
- Uses the existing FastAPI runtime and PostgreSQL database.
- Owns authentication, user isolation, persistence, history, summaries, metrics, and permissions.
- Exposes OpenAPI-compatible Actions.
- Computes deterministic recommendation and progression decisions.
- Stores all long-term data outside ChatGPT memory.

3. Decision and Training Engine

- Selects skill, exercise, challenge intensity, and retry strategy.
- Uses deterministic rules for MVP.
- Never delegates scoring or progress claims entirely to the LLM.

4. PostgreSQL database

- Extends the existing Compass/Self-Manage Postgres schema.
- Reuses existing exercise/media/plan/action-log concepts where useful.
- Adds mental-skill-specific tables for skills, scenarios, sessions, events, summaries, muscle map, observations, and patterns.
- Supports a layered memory architecture.

5. Future app / field mode

- Can deliver notifications, check-ins, timers, richer visuals, sensors, and push flows.
- This should not be promised as a Custom GPT-only ability.

## Custom GPT Limitations

Official OpenAI documentation for GPT Actions describes Actions as API calls configured with an OpenAPI schema and authentication such as none, API key, or OAuth. A GPT can use Actions after the user interacts, but a Custom GPT should not be treated as a reliable background worker or notification system. Official documentation also notes GPTs can use either Actions or Apps, but not both in the same GPT configuration.

Sources:

- https://help.openai.com/en/articles/9442513
- https://platform.openai.com/docs/actions

## Multi-User Identity Model

The system is intended for multiple users. At session start, the GPT/backend must resolve which Compass user is speaking and load only that user's profile, muscle map, history, and recommendations.

MVP identification can start with a lightweight user selector or a recognized display name, but this is only a convenience mechanism. A name alone is not strong authentication. The backend should treat name-based identification as an MVP resolution step and keep the architecture ready for real authentication later.

Rules:

- Every persistent record is scoped to one user.
- Context loading always requires a resolved user.
- If the user is ambiguous, the GPT asks a short clarification before loading profile data.
- The GPT must not accept "I am X" as strong proof in a multi-user production setting.
- Future production should connect this to real Compass authentication.

## MVP Boundary

MVP may begin with a small known-user registry and three skills:

- PAUSE
- FRUSTRATION_TOLERANCE
- AROUSAL_REGULATION

It includes persistent per-user history, session summaries, a simple muscle map, 3-5 exercises per skill, baseline/retest, basic recommendations, and safety guardrails.

## Integration Boundary

This is not a separate service or database. The MVP should be implemented as a Compass module, for example under `training_runtime/api/routes/mental_skills.py`, `training_runtime/services/mental_skills/`, and a Postgres migration in the existing Alembic flow.
