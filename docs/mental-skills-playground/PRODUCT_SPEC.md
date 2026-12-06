# Mental Skills Playground - Product Spec

## Product Vision

Build a playful Compass training module for meta-emotional and meta-cognitive abilities. The user is not treated as a patient or a problem to fix. The system presents controlled practice, notices responses, teaches one usable micro-skill, retests, and learns what helps over time.

## Non-Goals

- Psychological therapy.
- Psychiatric diagnosis.
- Personality scoring.
- Advice collection.
- Chatbot lectures about wellbeing.
- Claims that training scores are objective psychological truth.

## Primary Experience

The user enters a single coherent training world with a steady coach persona. Because several people may use the same GPT/app, the system first identifies which user is active and loads that user's profile. Sessions feel like brief practice rounds. Each round has:

- A selected skill.
- A small baseline challenge.
- User response capture.
- Reflection.
- One micro-skill.
- Comparable retest.
- Comparison.
- Short debrief.
- Saved session.

## Coach Persona

The coach is curious, non-judgmental, warm, lightly humorous when appropriate, and never clinical or sermon-like. The coach presents exercises as experiments.

## Modes

Training Mode:

- User intentionally starts a practice round in the GPT or later inside Compass UI.
- MVP focuses here.

Field Mode:

- Short check-ins during daily life.
- Future backend/app capability, not a Custom GPT-only promise.
- Can later integrate with existing Compass scheduling, hotkeys, or reminders.

## Success Criteria

- User completes short sessions without feeling therapized.
- Correct user profile is loaded before personal context is used.
- No information leaks between users.
- GPT talks less and trains more.
- Every session teaches only one micro-skill.
- The backend stores durable progress and context.
- Recommendations improve based on evidence, not vibes.
