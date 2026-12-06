# Mental Skills Playground - Actions API

## GPT Actions Fit

The Custom GPT talks to the Compass backend through OpenAPI-described Actions. Official OpenAI documentation supports Actions with OpenAPI schemas and authentication. For MVP, use API key or OAuth depending on the deployment environment. For multi-user production, use real Compass authentication, not self-reported identity.

Current MVP implementation supports optional API-key enforcement through:

`MENTAL_SKILLS_ACTIONS_API_KEY`

When this environment variable is set, requests to `/api/mental-skills/*` must include:

`Authorization: Bearer <key>`

When it is not set, the local development API remains open for easier testing.

Sources:

- https://help.openai.com/en/articles/9442513
- https://platform.openai.com/docs/actions

## Endpoints

Recommended Compass route prefix:

`/api/mental-skills`

## User Resolution

Because the product is intended for multiple users, the GPT must not load a profile until the backend has resolved the active user. MVP can use a known display name or alias, while production should use Compass authentication.

POST `/api/mental-skills/identity/resolve`

- Input: display name, alias, or other available identification signal.
- Output: resolved user context, or an ambiguity response that asks the GPT to clarify.

GET `/api/mental-skills/users`

- MVP/admin endpoint for listing known local users if needed by the GPT setup flow.

Implemented MVP endpoints:

- `POST /api/mental-skills/identity/resolve`
- `GET /api/mental-skills/users`
- `GET /api/mental-skills/user/context?user_id=...`
- `GET /api/mental-skills/user/profile?user_id=...`
- `GET /api/mental-skills/skills`
- `GET /api/mental-skills/skills/{skill_id}/history?user_id=...`
- `GET /api/mental-skills/training/recommendation?user_id=...`
- `GET /api/mental-skills/training/session-script?user_id=...&skill_id=...&exercise_id=...`
- `POST /api/mental-skills/sessions/start`
- `POST /api/mental-skills/sessions/{id}/event`
- `POST /api/mental-skills/sessions/{id}/complete`
- `POST /api/mental-skills/observations`
- `GET /api/mental-skills/patterns?user_id=...`
- `POST /api/mental-skills/reflection`
- `GET /api/mental-skills/progress?user_id=...`

GET `/api/mental-skills/user/context`

- Returns the small current context packet for the authenticated user.
- Requires a resolved user.

GET `/api/mental-skills/user/profile`

- Returns preferences and safety-relevant profile fields.

GET `/api/mental-skills/skills`

- Returns active skill catalog.

GET `/api/mental-skills/skills/{skill_id}/history`

- Returns focused history for one skill.

GET `/api/mental-skills/training/recommendation`

- Returns the next recommended skill, exercise, and difficulty.

GET `/api/mental-skills/training/session-script`

- Returns a deterministic training script for the GPT coach.
- Includes opening, baseline, reflection, one micro-skill, retest, debrief, event types to save, and safety constraints.
- Keeps the LLM from inventing the core training structure.

POST `/api/mental-skills/sessions/start`

- Starts a session.

POST `/api/mental-skills/sessions/{id}/event`

- Stores baseline response, reflection, rating, stop, retest response, or safety event.

POST `/api/mental-skills/sessions/{id}/complete`

- Completes session, saves summary, updates muscle map.

POST `/api/mental-skills/observations`

- Saves a field observation.

GET `/api/mental-skills/patterns`

- Returns discovered patterns with evidence count.

POST `/api/mental-skills/reflection`

- Saves reflection text.

GET `/api/mental-skills/progress`

- Returns cautious training progress indicators.

## Action Timing

Do not assume the GPT can call an Action before the user's first message. After greeting or after the user initiates training, the GPT should call `/user/context`.

In a multi-user flow, the GPT should first identify or resolve the user, then call context loading. If the backend reports ambiguity, the GPT asks a short disambiguation question.
