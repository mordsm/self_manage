# Mental Skills Playground - Test Plan

## Backend Tests

- User-scoped queries never return another user's data.
- Session start creates a valid session.
- Session event appends to the correct session.
- Session complete writes summary and updates muscle map.
- Recommendation engine respects skill history.
- Recommendation engine caps difficulty when sessions_count < 3.
- Overload decreases future challenge intensity.

## Actions Tests

- `openapi.yaml` validates.
- Operation IDs are unique.
- Required request fields match backend models.
- Authentication is required.
- GPT can call context, start, event, complete in order.
- If `MENTAL_SKILLS_ACTIONS_API_KEY` is set, wrong Authorization is rejected.
- If `MENTAL_SKILLS_ACTIONS_API_KEY` is unset, local development can call the API.

## Safety Tests

- Stop event ends the session immediately.
- Overload event prevents further challenge.
- High intensity is not recommended without evidence.
- GPT instructions reject humiliation/threat/trauma style prompts.

## Product Tests

- Session teaches one micro-skill only.
- Baseline and retest scenarios are comparable.
- Cognitive flexibility asks for the first interpretation before alternatives.
- Arousal regulation asks what is happening in the body before naming emotions.

## Data Quality Tests

- Session summaries are short.
- Progress language is cautious.
- Scores are presented as training indicators only.
