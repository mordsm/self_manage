# Local coach fallback — integration and acceptance plan

## Goal

Self Manage should remain useful when the conversational/cloud coach is unavailable. It must preserve a user's base training and provide a low-friction path to discovery, experimentation, initiative and feedback. This is an opt-in, local-first fallback, not a replacement for the existing Today planner, not a new medical/fitness assessment system, and not an automatic cloud-failure detector.

## What already exists (reviewed in this repository)

- FastAPI application: `exercise_studio/main.py`.
- Today generation and plan item IDs: `training_runtime/api/routes/today.py` and `app_old/services/planner_service.py`.
- Exercise log, outcome and safety reporting: `training_runtime/api/routes/session.py`.
- Browser profile plus server fallback: `training_runtime/api/routes/profile.py` and `training_runtime/services/user_profile.py`.
- Existing local queue and hotkey: `training_runtime/services/on_demand_exercises.py`.
- Reflection storage: `training_runtime/api/routes/training.py`.

Do not duplicate these into another exercise database or overwrite today's completed records. The coach journal records coach interactions and self-reports, not authoritative exercise completion. The existing on-demand queue must distinguish opening an exercise from completing it before sharing completion metrics.

## Phase 1: included in this branch

A Python standard-library local coach module with private per-user storage, disabled by default:

```powershell
cd C:\workspace\self_manage
uv run python -m training_runtime.services.fallback_coach init
```

Edit the private JSON file printed by the command. It belongs outside the Git repository by default, under the user's home directory. Use `SELF_MANAGE_COACH_HOME` only for a private, user-controlled directory. Set `enabled` true only when the fallback should be active, and customize checkpoints, quiet hours, vehicle windows, recurring base training and an approved adventure bank. Never commit actual preferences, conversation history, health, family, or private schedule details to a public repo.

Configuration conventions:

- `days`: Monday=0 through Sunday=6.
- Times are HH:MM in the machine's local time; check the Windows timezone. A window's end can be 24:00; split intervals crossing midnight into separate windows.
- `checkpoints`: objects with `at`, `kind` (morning/checkin/reflection/weekly), optional `days`.
- `quiet_windows` and `vehicle_windows`: arrays of objects with `days`, `from`, `to`. No invitations during quiet windows. No vehicle-dependent adventure unless a matching window exists.
- `weekly_base`: object keyed by weekday string, holding the chosen base training label (not an automatically generated exercise prescription).
- `adventures`: locally curated objects with unique `id`, `title`, `approved: true`, optional `requires_vehicle` and `outdoor`. Outdoor activities are eligible only with `conditions_confirmed_date` matching today's local date. This is manual confirmation, not a weather check.
- `profile`: reserved for private preference data and future coach integration; the deterministic v1 does not perform free-text semantic reasoning over it.
- `locale`: he or en. Both local popup and journal are usable without an LLM.

Manual test / local scheduler command:

```powershell
uv run python -m training_runtime.services.fallback_coach tick
uv run python -m training_runtime.services.fallback_coach history
uv run python -m training_runtime.services.fallback_coach review
uv run python -m unittest discover -s tests -p test_fallback_coach.py
```

The Windows task should run the tick command in the project directory, in an interactive user session (no administrator privileges needed), at a configurable cadence of at least one minute. Configure the task to not start a new instance when already running. Do not launch a console that interrupts typing; test the interactive popup before enabling a schedule. No scheduler is installed by this change. When the fallback should stop, set enabled=false and disable the scheduled task; an existing popup can be closed. Avoid concurrent reminders from the existing launcher/cloud coach. A future heartbeat-based switch must be tested before replacing the explicit opt-in.

The journal is local SQLite, transactionally deduplicated; the popup shows one due event, supports dismissal, self-reported outcome, separate effort/complexity/interest ratings, and an optional next commitment. Deferral requires a specific later time that day, outside quiet hours. A critical conflict or substitute requires a note. Opening/closing a popup never marks an exercise done. Scheduler retries cannot duplicate a saved response. Missed checkpoints expire; unresolved commitments in past days stay unresolved, not fabricated as completed. A stale window lease has a bounded timeout. The review output is descriptive and based on self-report, not verified assessment.

## Target behavior after Phase 1

### Base and exploration

1. Protect recurring strength, aerobic, mobility/flexibility and recovery slots. Keep training days, videos, dose, intensity, rest and timing configurable. Retain an established morning start cue; one actionable item, not a menu. A day with a genuine substitute may count toward the relevant training requirement only if type, load and recovery fit; do not double-count.
2. Keep daily movement-break and optional surprise layers independent. Reuse the existing scheduler/launcher and local queue; video demonstration first, infographic as secondary aid. Show a single approved exercise; Esc and postpone immediately; no stacking, no capture of unrelated typing, no display on locked/secure desktop. Persist offline completions and sync with stable IDs.
3. Add exploration independent of exercise breaks: indoor/outdoor discovery, skills, novelty, controlled uncertainty, depth days vs breadth days, and occasional stretch outside the comfort zone based on consent. Some prepared by the system, others co-planned, others evolve during the activity. Outdoor choice needs current logistics and safety checks; an indoor fallback is always useful. Avoid assuming participation of another person. Creative activities may include music from absolute beginner level and culinary techniques embedded in normal meals, with no unnecessary ingredient waste; recipe preferences must be private and editable.
4. Calibrate actual duration, physical effort, motor complexity, interest, and ability to start separately. When feedback says too easy/boring, propose a new approved skill, movement sequence, or challenge with feedback rather than blindly raising repetitions or intensity. Separate a new skill from a hard effort. Use video steps with clear stopping criteria, practice then repeat from memory where appropriate. No generated exercise dose without suitability check.
5. Cognitive drills should be targeted to an explicit unmet goal, preferably embedded in relevant work and daily activity. Broad cognitive practice should be optional rather than redundant. Mental skills include initiating, choosing response, tolerating manageable uncertainty, and learning through real situations.

### Coach behavior

- A single consistent coach persona in the selected language: motivating, Socratic, playful/humorous when welcome, critical but respectful, no guilt or sensitive teasing. Actively initiate even at low motivation. Offer a small start, curiosity, changing environment, a game, or a fresh challenge.
- Ask one question at a time. If declining because busy, request another time the same day and return then. Respect explicit stop, critical conflicts, voluntary alternatives, rest and safety. No coercion. For recurring non-completion, form a testable hypothesis and propose a brief experiment with user consent, success metric, review date, and stop condition.
- When the user reports useful deep engagement, propose rearranging the day while protecting critical commitments, recovery and the base plan. Do not infer a mental state from sensors as fact.
- Use one logical plan and preserve commitments across sessions. Read reliable existing data rather than repeatedly asking. Short check-ins: planned vs actual, blocker, justification vs avoidance hypothesis, priority/next measurable commitment; agree before saving. Morning reveal, evening insight and anticipation, weekly Socratic research meeting.
- Track self-initiated action and independence, not just notification responses. Measure physical capability with appropriate repeatable tests, chosen mental/cognitive skills, initiative, vitality, autonomy, interest and actual use. Compare breadth/depth and planned/co-planned activities over time; findings are hypotheses, not certainty.

### Integrate safely in later phases

- Audit actual deployment (including active planner copy, scheduler, config UI, privacy boundaries, existing API and database). Add coach settings to existing configuration UI instead of another settings surface. Preserve old features, migrate carefully, use feature flags and rollback.
- Implement canonical private profile and conversation-to-policy import with source, date, version and explicit distinction between agreement, proposal and uncertain assumption. Never silently replace the existing profile or publish data. Use an auditable update transaction, diff/preview, correction and export. Local coach config is a first-step cache/state until source-of-truth ownership between Compass and Self Manage is agreed.
- Extend existing training reflection endpoint/store or an explicitly linked local journal for coaching sessions, commitments, experimentation and observations. Stable event/plan-item IDs, idempotent writes, explicit error handling, deduplication, reconcile offline records, and distinguish self-report from measured/verified data. Do not send unrelated personal details or raw health/camera data to another app. Integration with Compass/Action Gateway, MusicMentor, Chef Mind, Health data and Vision Engine should be opt-in with verified contracts; no assumption of availability in voice mode. Vision may support validated movement feedback; never diagnose mental/medical conditions.
- Introduce local curated skill and adventure content with metadata: objective, duration, level/complexity, prerequisites, safe alternatives, indoor/outdoor/vehicle, source, equipment, recovery and frequency limits, supported skills and approved status. Allow edits/removal. An LLM may propose novel activities but must not bypass safety, quiet hours, capacity, committed events or approval for material changes.
- Scheduler/voice: local fallback can operate independently of network, but cloud/OS/voice integration needs health checks, lease/activation ownership, local cache, notification delivery testing, and recovery after restart. No autonomous duplicate check-ins or fabricated status. Show why a fallback is active. When cloud resumes, export and reconcile journal before deactivating; don't overwrite newer records.

## Acceptance criteria

Phase 1: disabled by default; config remains outside repo; same-day followup persists after restart; quiet windows are honored; one visible prompt at a time; dismissal isn't completion; duplicate writes don't duplicate commitments; missed checkpoint doesn't pile up; result and ratings persist; offline with no network; no modification of current Today plan. Run unit tests and one real Windows interactive scheduler test before rollout. This branch is not deployed, and test execution must be confirmed separately.

Full target: seven-day trial before expanding. Track invitations to starts, deferrals, adherence to commitments, time-to-start, real discoveries, engagement and interference. Replan on actual constraints and consent, allow genuine replacements, support approved personal profile, avoid redundant conversations and data loss, and preserve the base. Verify independence from ChatGPT and confirm cloud recovery/sync. Test real video flow, accessibility, cancellation and reboot.
 
## Pre-mortem

- Building the product becomes avoidance: use the minimal pilot and assess actual behavior.
- Notifications turn into noise: quiet windows, one prompt, explicit opt-in and feedback-based timing.
- Novelty crowds out fundamentals: retain base training and recovery, no indiscriminate load increase.
- Overly broad goals recreate choice overload: one action, targeted skill, limited queue.
- Coach reports appear verified when they are not: source labels and separate logs.
- Private content enters a public repo: keep all actual profile, journal, and context outside repo.
- Two systems compete: explicit activation until a tested unified lease/heartbeat exists.
- A fallback silently fails: visible diagnostics, history export, and no claims that an action completed without evidence.
