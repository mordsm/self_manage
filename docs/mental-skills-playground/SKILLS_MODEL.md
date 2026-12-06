# Mental Skills Playground - Skills Model

## Principle

Skills are data, not hard-coded branches. The backend should be able to add new skills without rewriting the core training loop.

## Initial Skill Catalog

PAUSE:

- Creates space between stimulus and response.
- MVP skill.

FRUSTRATION_TOLERANCE:

- Helps the user stay stable when something is delayed, broken, or not working.
- MVP skill.

AROUSAL_REGULATION:

- Notices and lowers physical or emotional activation.
- MVP skill.

Future skills:

- STIMULUS_TOLERANCE
- COGNITIVE_FLEXIBILITY
- PERSON_ACTION_SEPARATION
- PERSPECTIVE_TAKING
- BALANCED_ATTENTION
- LOAD_AWARENESS

## Skill Fields

- skill_id
- name
- description
- training_goal
- contraindications
- allowed_challenge_types
- micro_skills
- exercise_templates
- progression_rules
- safety_rules

## Muscle Map Fields

- current_training_level
- confidence
- sessions_count
- recent_performance
- trend
- last_trained_at
- preferred_exercises
- ineffective_exercises
- known_triggers
- effective_regulation_methods

## Scoring Stance

Scores are training indicators only. They should never be presented as objective psychological truth or as a label for the person.

