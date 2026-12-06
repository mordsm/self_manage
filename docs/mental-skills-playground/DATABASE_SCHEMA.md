# Mental Skills Playground - Compass/PostgreSQL Database Schema

## Integration Rule

This schema extends the existing Compass/Self-Manage PostgreSQL database. Do not create a separate SQLite database or independent persistence layer.

Existing project facts:

- `docker-compose.yml` runs PostgreSQL 16.
- Existing SQLAlchemy models already use PostgreSQL `JSONB`.
- Existing exercise infrastructure includes `domain`, `exercise`, `exercise_media`, `plan`, `plan_item`, and `action_log`.

Mental Skills Playground should reuse `exercise` / `exercise_media` for reusable drill content where practical, and add dedicated tables for scenario sessions, muscle map, memory layers, and GPT Actions state.

## Tables

users:

- id
- display_name
- normalized_display_name
- aliases_json
- auth_subject
- created_at
- timezone

MVP note: if Compass already has or gains a canonical user table, use that instead of introducing a parallel identity table. Mental-skill tables should reference the canonical Compass user id.

Name-based fields are for user resolution, not strong security. `normalized_display_name` and `aliases_json` can help the GPT/backend map "Moshe", "משה", or another known nickname to the same user, but production must use real authentication.

user_identity_claims:

- id
- user_id
- claim_type
- claim_value
- confidence
- last_seen_at

Used for MVP/lightweight identification signals such as display name, nickname, or local profile selector.

user_profiles:

- user_id
- coach_style
- consent_version
- preferences_json
- safety_notes_json

skills:

- id
- code
- name
- description
- is_active

skill_exercises:

- id
- skill_id
- slug
- title
- description
- challenge_type
- min_level
- max_level
- template_json
- safety_json

Compass reuse option: for simple drills, records can map to existing `exercise.id`. If the drill requires scenario generation, baseline/retest templates, or controlled challenge metadata, keep that metadata in `mental_skill_exercise` and optionally reference `exercise_id`.

muscle_map_entries:

- id
- user_id
- skill_id
- current_training_level
- confidence
- sessions_count
- recent_performance_json
- trend
- last_trained_at
- preferred_exercises_json
- ineffective_exercises_json
- known_triggers_json
- effective_regulation_methods_json

training_sessions:

- id
- user_id
- skill_id
- exercise_id
- mode
- status
- challenge_intensity
- started_at
- completed_at
- stopped_at

Recommended Postgres columns:

- id: UUID or bigint primary key, matching Compass conventions.
- user_id: FK to Compass user.
- skill_id: FK to mental skill.
- exercise_id: optional FK to existing `exercise`.
- mental_skill_exercise_id: optional FK to dedicated exercise template.

session_events:

- id
- session_id
- event_type
- payload_json
- created_at

session_summaries:

- id
- session_id
- summary_text
- metrics_json
- next_step
- created_at

observations:

- id
- user_id
- skill_id
- source
- note
- payload_json
- observed_at

patterns:

- id
- user_id
- skill_id
- pattern_type
- evidence_count
- summary
- confidence
- updated_at

reflections:

- id
- user_id
- session_id
- text
- created_at

## Constraints

All personal tables include `user_id` either directly or through a session relationship. API queries must always scope by authenticated Compass user.

Use Alembic migrations in the existing project migration flow. JSON fields should use PostgreSQL `JSONB`, not generic text blobs.

Before returning profile/history/context, the backend must resolve exactly one user. If zero or multiple users match the provided signal, return an ambiguity response instead of guessing.
