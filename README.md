# Self Manage

Self Manage is a local exercise-planning app for daily cognitive, mental, and physical practice. It creates a small "Today" plan, opens each exercise as a guided session, and lets an admin add or edit exercises.

The current design is intentionally local-first:

- The exercise library and daily plans live on the app/server database.
- Each user's profile preferences live on that user's browser/device with `localStorage`.
- This lets the same app serve different people or devices without requiring accounts yet.

## Run

From the project root:

```powershell
uvicorn exercise_studio.main:app --reload
```

Open the app through the server, not by opening HTML files directly:

```text
http://127.0.0.1:8000/static/index.html
```

If port `8000` is blocked on Windows, use another port:

```powershell
uvicorn exercise_studio.main:app --reload --port 8001
```

For Windows Task Scheduler, use the guarded launcher so repeated triggers do
not open another screen while the app is already running:

```powershell
powershell.exe -ExecutionPolicy Bypass -WindowStyle Hidden -File "C:\workspace\self_manage\scripts\start_self_manage.ps1"
```

To recreate the reminder task after deleting it by mistake, run PowerShell as
your normal Windows user. This runs the guarded launcher every 30 minutes:

```powershell
schtasks /Create /TN "self_manage_idle_exercises" /SC MINUTE /MO 30 /F /TR "powershell.exe -ExecutionPolicy Bypass -WindowStyle Hidden -File ""C:\workspace\self_manage\scripts\start_self_manage.ps1"""
```

The launcher starts the local server if needed. If the server is already up, it
checks `/page-state`; the Today page and active exercise session page keep that
flag on with a heartbeat while either is open, so another trigger will not open
a duplicate page.

Hourly reminder speech is controlled by `.env`:

```text
SELF_MANAGE_HOURLY_REMINDER_TEXT=...
SELF_MANAGE_HOURLY_REMINDER_INTERVAL_MINUTES=120
SELF_MANAGE_HOURLY_REMINDER_START_HOUR=9
SELF_MANAGE_HOURLY_REMINDER_END_HOUR=17
```

## On-Demand Exercise Hotkey

Self Manage can also run in pull mode: prepare a local queue in the morning,
then pull one pending exercise at a time with a global hotkey.

Prepare or refresh today's local queue:

```powershell
cd C:\workspace\self_manage
uv run python scripts\on_demand_exercise.py prepare
```

Install the automatic morning prepare task:

```powershell
schtasks /Create /TN "self_manage_prepare_daily_exercises" /SC DAILY /ST 07:30 /F /TR "powershell.exe -ExecutionPolicy Bypass -WindowStyle Hidden -File ""C:\workspace\self_manage\scripts\prepare_daily_exercises.ps1"""
```

The scheduled task writes its log to:

```text
logs/prepare_daily_exercises.log
```

Run the next pending exercise once:

```powershell
uv run python scripts\on_demand_exercise.py trigger
```

Listen in the background for `Ctrl+Alt+E`:

```powershell
uv run python scripts\on_demand_exercise.py listen --hotkey ctrl+alt+e
```

The queue defaults to:

```text
data/daily_exercises.json
```

Environment overrides:

```text
SELF_MANAGE_DAILY_EXERCISES_FILE=C:\workspace\self_manage\data\daily_exercises.json
SELF_MANAGE_EXERCISE_HOTKEY=ctrl+alt+e
```

Each hotkey press marks only the next pending item as completed, starts TTS in a
background thread, and opens a half-screen Tkinter window with the exercise text
and a button for its visual guide.

## Main Pages

- Today: `http://127.0.0.1:8000/static/index.html`
- Profile: `http://127.0.0.1:8000/static/profile.html`
- Create exercise: `http://127.0.0.1:8000/admin/exercises/create`
- Edit exercises: `http://127.0.0.1:8000/admin/exercises`
- API docs: `http://127.0.0.1:8000/docs`

## Profile Preferences

The profile page saves preferences on the current device/browser. This is why a PC and an Android phone can each keep different settings.

Saved profile settings include:

- Difficulty level, from `1` to `10`.
- Subjects to exclude: `cognitive`, `mental`, `physical`.
- Domains/sub-subjects to exclude, such as balance or memory.
- Reading mode:
  - `Steps`: read one step at a time.
  - `Smooth`: read the full guidance with a 4 second pause between steps.
- Reading language:
  - Hebrew
  - English

When Today is generated, the browser sends its local profile to `/api/today/generate`. The server uses it only for that generation request.

## Daily Plan Generation

The planner chooses active exercises from active domains and tries to rotate domains/exercises so the daily plan is not repetitive.

The profile affects generation:

- Exercises above the chosen difficulty are filtered out.
- Excluded subjects are skipped.
- Excluded domains are skipped.

If the profile excludes too much, generation returns a clear API error instead of silently creating a bad plan.

## Exercise Subjects And Domains

Subjects are the top-level exercise kinds:

- `cognitive`
- `mental`
- `physical`

Domains are sub-subjects stored in the `domain` table. Examples include attention, memory, strength, cardio, breathing, recovery, and any added domain such as balance.

Today cards use a light subject color and a subject image so the type is easy to scan.

## Bilingual Exercise Text

Exercises can store text in both Hebrew and English. The default fields are still used normally, and an optional `i18n` JSON block stores translations.

The English fields are available in Admin Create and Admin Edit:

- English label
- English notes
- English how-to steps
- English measurement
- English common mistakes

When the Profile language is English, the session page uses `i18n.en` text when present. If English text is missing, it falls back to the default exercise text. The speech reader also detects Hebrew text and uses a Hebrew voice as a fallback, so Hebrew content should not be read as only numbers.

## Media

Exercises can include media:

- Images
- Videos, including YouTube URLs
- Audio

Local images are served from:

```text
training_runtime/web/static/img
```

Admin Edit supports choosing an image from the filesystem and uploading it into the static image folder.

## Exercise Outcomes And Safety

Each saved exercise session can record more than completion and duration:

- The metric being measured.
- Whether a higher or lower value is better.
- A numeric value before the exercise.
- A numeric value after the exercise.
- Whether pain, dizziness, a safety issue, or another warning sign occurred.
- Safety feedback describing what happened.

Before and after values must be entered together using the same scale. When a
safety issue is checked, a description is required. The latest saved values are
loaded when the session is reopened.

These fields allow Agent Forge to distinguish an exercise that was merely
completed from one that produced a measured improvement.

After an exercise log commits, Self Manage automatically submits the exercise,
session, outcome, and safety evidence to Agent Forge in a background task.
Self Manage continues saving normally if Forge is temporarily unavailable.

## Training Reflection API

The old `self_trainer` API has been folded into Self Manage. Compass can now use
Self Manage as the single self-practice agent for both exercise planning and
training/reflection memory.

Supported reflection endpoints:

- `GET /training/context?user_id=moshe`
- `POST /training/sessions`
- `POST /training/history/search`
- `GET /training/progress?user_id=moshe&period=last_30_days`

These endpoints store reflective coaching sessions such as triggers, body
signals, emotions, chosen values, if-then plans, key insights, and distress
before/after. They are separate from exercise completion logs, but live inside
the same Self Manage service so Compass no longer needs a separate
`self_trainer` runtime.

## YouTube Import

The Create Exercise page can import a YouTube exercise from a URL.

Supported examples:

- `https://www.youtube.com/watch?v=...`
- `https://youtu.be/...`
- `https://www.youtube.com/shorts/...`

The importer creates a new exercise, stores the YouTube URL as media, and can use a custom title override.

## Important Files

- `exercise_studio/main.py`: FastAPI app, static mounts, router registration.
- `training_runtime/api/routes/today.py`: Today API and generation endpoint.
- `training_runtime/api/routes/session.py`: Session API payload and logging.
- `training_runtime/api/routes/profile.py`: Server profile API fallback.
- `training_runtime/services/plan_generator.py`: Planner copy kept aligned.
- `app_old/services/plan_generator.py`: Active planner used by Today generation.
- `training_runtime/web/static/index.html`: Today page.
- `training_runtime/web/static/profile.html`: Device profile page.
- `training_runtime/web/static/js/profile.js`: Saves profile to browser `localStorage`.
- `training_runtime/web/static/js/today.js`: Sends the local profile when generating Today.
- `training_runtime/web/static/js/session.js`: Session UI, speech, reading mode, language selection.
- `exercise_studio/admin/templates/exercises_list.html`: Create Exercise admin page.
- `exercise_studio/admin/templates/admin_exercises.html`: Edit Exercise admin page.
- `exercise_studio/admin/static/js/admin_create_exercise.js`: Create Exercise behavior.
- `exercise_studio/admin/static/js/admin_exercises.js`: Edit Exercise behavior.

## Troubleshooting

Use server URLs such as `http://127.0.0.1:8000/static/index.html`. Opening files with `file:///C:/...` breaks API and static paths.

If media fails to load, check that the path is a server path such as:

```text
/static/img/example.png
```

If profile changes do not affect the plan, click `Generate today` again. Existing plans are not automatically rebuilt until generation runs.

If English speech is unclear, add English text to that exercise in Admin Edit. The language setting chooses the reading language; it does not automatically translate old exercise content.
