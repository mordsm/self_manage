# Mental Skills Playground - Memory Architecture

## Rule

Do not rely on ChatGPT Memory for durable personal data. The Compass PostgreSQL backend is the source of truth.

## Layers

Layer 1 - Raw Events:

- Every session event, response, rating, stop request, selected skill, scenario, and exercise result.

Layer 2 - Session Summaries:

- Short structured summary after each session.

Layer 3 - Skill History:

- Aggregated history per skill.

Layer 4 - User Model:

- Accumulated picture of preferences, triggers, effective methods, and known risks.

Layer 5 - Current Context:

- Small context packet returned to the GPT at the start of a session.

## Context Loading

The GPT should call `GET /api/mental-skills/user/context` after the user's first message. It should not receive full history every turn.

Focused retrieval examples:

- `GET /skills/{skill_id}/history?period=6_months`
- `GET /patterns`
- `GET /progress`

## Privacy

Multi-user support requires hard user isolation. The MVP may use one user, but the schema must include user ownership from day one.

## Profile Loading

The backend loads profile and memory only after resolving one active user. A display name can be used as an MVP signal, but if it matches several users or is missing, the GPT must ask for clarification before any personal context is returned.
