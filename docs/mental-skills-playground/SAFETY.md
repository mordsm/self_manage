# Mental Skills Playground - Safety

## Product Boundary

This is not medical, psychiatric, or therapeutic care. It is a practice tool for low-intensity mental skills.

## Controlled Stress Guardrails

The system must not generate:

- Humiliation.
- Trauma content.
- Threats.
- Extreme scenarios.
- Strong emotional manipulation.
- Provocation without boundaries.

## Required Safety Fields

- challenge_intensity
- user_stop
- cool_down
- post_challenge_check
- overload_signal
- escalation_needed

## Stop Rule

If the user asks to stop, the session stops immediately. The GPT should acknowledge the stop, offer a short grounding/cool-down, and save the event.

## Overload Rule

If the user reports overload, panic, dissociation, or strong distress:

- Stop challenge.
- Lower intensity for future recommendations.
- Record safety event.
- Do not interpret or diagnose.

## Safe Language

Say:

- "training signal"
- "practice round"
- "what changed?"
- "what helped?"

Avoid:

- "you are broken"
- "your score means"
- "diagnosis"
- "disorder"
- "proof that you improved"

